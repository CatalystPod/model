"""Placement and scheduling checks repeated on the programme study case (40 kW module)."""
import copy

from cpref.common import ROOT, load, merge
from cpref.placement import decide

from . import scheduling

CASE = load(ROOT / "automation" / "fixtures" / "study-case.json")
B4 = load(ROOT / "software" / "fixtures" / "b4-cases.json")
G, A = CASE["given"], CASE["assumed"]
BASE_KW = round(G["it_peak_kw"] - G["nodes"] * A["node_kw"], 3)


def power_table():
    """IT power against what the module can carry, by outdoor temperature."""
    rows = []
    for c in (10, 20, 25, 30, 35, 40, 45):
        limit = G["module_kw"] / (1 + scheduling.overhead(c))
        with_reserve = limit * (1 - scheduling.S["reserve_fraction"])
        rows.append({"outdoor_c": c, "module_kw_at_it_peak": round(G["it_peak_kw"] * (1 + scheduling.overhead(c)), 2),
                     "it_limit_kw": round(limit, 2), "it_limit_after_reserve_kw": round(with_reserve, 2),
                     "nodes_at_full_power": min(G["nodes"], int((limit - BASE_KW) // A["node_kw"])),
                     "nodes_after_reserve": min(G["nodes"], int((with_reserve - BASE_KW) // A["node_kw"]))})
    return rows


def placement(replicas, held=0, outdoor_c=25):
    snap = copy.deepcopy(B4["snapshot"])
    limit = round(1000 * G["module_kw"] / (1 + scheduling.overhead(outdoor_c)))
    seen = {"observed_at": snap["headroom"]["thermal"]["loop-1"]["observed_at"], "quality": "GOOD"}
    room = {"limit_w": limit, "used_w": round(1000 * BASE_KW), "reserve_w": round(limit * scheduling.S["reserve_fraction"]), **seen}
    snap["headroom"] = {"electrical": {"module": room}, "thermal": {"loop-1": dict(room)}}
    snap["nodes"] = [{**n, "circuit": "module", "state": "HELD" if i < held else "IN_SERVICE"}
                     for i, n in enumerate(n for n in snap["nodes"] if n["accelerators_total"])]
    got = decide(merge(B4["requests"]["batch"], {"replicas": replicas}), snap, B4["now"])
    return {"nodes_asked": replicas, "nodes_held": held, "decision": got["decision"], "reasons": got["reasons"]}


def schedules():
    """Same jobs, hours and traces as G3, but every job needs one whole node."""
    fx = copy.deepcopy(scheduling.FX)
    fx["site"].update(electrical_limit_kw=G["module_kw"], contingency_limit_kw=G["module_kw"] * A["contingency_share"], base_it_kw=BASE_KW,
                      cooling_kw_at_20c=A["cooling_it_kw_at_20c"], cooling_derate_kw_per_c=A["cooling_derate_kw_per_c"])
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
    return {"claim_basis": "SYNTHETIC", "given": G, "assumed": A, "other_it_kw": BASE_KW, "power": power_table(),
            "placement": [placement(3), placement(2), placement(2, held=1), placement(2, held=2)],
            "scheduling": schedules(),
            "storage": {"replicas": A["storage_replicas"], "nodes_left_after_one_loss": G["nodes"] - 1,
                        "can_restore_full_replication": G["nodes"] - 1 >= A["storage_replicas"]}}
