"""Placement and scheduling checks repeated on the programme study case (40 kW IT ceiling)."""
import copy

from cpref.common import ROOT, load, merge
from cpref.placement import decide

from . import scheduling

CASE = load(ROOT / "automation" / "fixtures" / "study-case.json")
B4 = load(ROOT / "software" / "fixtures" / "b4-cases.json")
G, A = CASE["given"], CASE["assumed"]
BASE_KW = round(G["it_peak_kw"] - G["nodes"] * A["node_kw"], 3)


PEAK_SUPPLY_KW = G["supply_overhead_factor"] * G["supply_base_kw"]
FACTOR = PEAK_SUPPLY_KW / G["it_peak_kw"]          # supply kW per IT kW at the hottest design hour


def it_limits(path_kw):
    """IT watts allowed by the supply path and by the IT ceiling, before reserve."""
    return path_kw / FACTOR, G["it_ceiling_kw"]


def power_table():
    rows = []
    for path in (G["supply_path_kw"], G["supply_path_alternative_kw"]):
        for reserve in (0, 0.1, 1 - 1 / 1.2):           # the last is a 20 percent margin over peak
            room = min(it_limits(path)) * (1 - reserve)
            rows.append({"path_kw": path, "reserve_fraction": round(reserve, 3), "it_limit_kw": round(room, 2),
                         "nodes_at_full_power": min(G["nodes"], int((room - BASE_KW + 1e-9) // A["node_kw"]))})
    return rows


def placement(replicas, path_kw, held=0):
    snap = copy.deepcopy(B4["snapshot"])
    seen = {"observed_at": snap["headroom"]["thermal"]["loop-1"]["observed_at"], "quality": "GOOD"}
    supply, ceiling = [{"limit_w": round(1000 * x), "used_w": round(1000 * BASE_KW), "base_w": round(1000 * BASE_KW), "reserve_w": round(1000 * x * A["reserve_fraction"]), **seen}
                       for x in it_limits(path_kw)]
    snap["headroom"] = {"electrical": {"module": supply}, "thermal": {"loop-1": ceiling}}
    snap["nodes"] = [{**n, "circuit": "module", "state": "HELD" if i < held else "IN_SERVICE"}
                     for i, n in enumerate(n for n in snap["nodes"] if n["accelerators_total"])]
    got = decide(merge(B4["requests"]["batch"], {"replicas": replicas}), snap, B4["now"])
    return {"path_kw": path_kw, "nodes_asked": replicas, "nodes_held": held, "decision": got["decision"], "reasons": got["reasons"]}


def schedules():
    """Same jobs, hours and traces as G3, but every job needs one whole node."""
    fx = copy.deepcopy(scheduling.FX)
    path = G["supply_path_kw"]
    fx["site"].update(electrical_limit_kw=path, contingency_limit_kw=path, base_it_kw=BASE_KW, reserve_fraction=A["reserve_fraction"],
                      overhead_base=FACTOR - 1, overhead_per_c_over_10=0, cooling_kw_at_20c=G["it_ceiling_kw"], cooling_derate_kw_per_c=0)
    for j in fx["jobs"]:
        j["kw"] = A["node_kw"]
    keep = scheduling.FX, scheduling.S
    scheduling.FX, scheduling.S = fx, fx["site"]
    try:
        rows = scheduling.run()["rows"]
        return {"rows": [{k: v for k, v in r.items() if k != "starts"} for r in rows], "disposition": scheduling.disposition(rows)}
    finally:
        scheduling.FX, scheduling.S = keep


def run():
    return {"claim_basis": "SYNTHETIC", "given": G, "assumed": A, "other_it_kw": BASE_KW, "peak_supply_kw": round(PEAK_SUPPLY_KW, 1), "power": power_table(),
            "placement": [placement(3, 60), placement(3, 66), placement(2, 60), placement(2, 60, held=1), placement(2, 60, held=2)],
            "scheduling": schedules(),
            "storage": {"replicas": A["storage_replicas"], "nodes_left_after_one_loss": G["nodes"] - 1,
                        "can_restore_full_replication": G["nodes"] - 1 >= A["storage_replicas"]}}
