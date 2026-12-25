"""Screen terrestrial variants against explicit vetoes. Run: python earth/variants.py

Plan-view and mass screens only. A pass is not a design; #11, #12, #16 and #28 own the real checks.
"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
from economics import model  # noqa: E402

NODE = {"kw": 10.2, "heat_kw": 38557 / 3412.14, "kg": 130.45, "depth_mm": 897, "cfm_per_kw": 157, "aux_kw": 0.6}
RACK_KG = 127
WITHDRAW_MM = 1197  # preliminary #11: 897 mm chassis plus 300 mm handling, range 1,097 to 1,347
REAR_MM = 600       # assumption
# Preliminary #11: a second ISO layout with rows of two racks across the module beside a 1,032 mm passage.
TRANSVERSE_RACKS = {"20ft-6": 2, "40ft-12": 8}
TRANSVERSE_CONDITION = "transverse rows only: needs a side-shifting lift and an egress review"
VARIANTS = {
    "edge-3": {"name": "Compact edge, purpose-built width", "length": 4000, "width": 3424, "racks": 2, "payload": None},
    "20ft-6": {"name": "20 ft ISO", "length": 5867, "width": 2350, "racks": 3, "payload": None},
    "40ft-12": {"name": "40 ft high-cube ISO", "length": 12032, "width": 2352, "racks": 6, "payload": 26330},
    "pb-12": {"name": "Purpose-built width, 12 nodes", "length": 11000, "width": 3424, "racks": 6, "payload": None},
}
COOLING_END_MM = 2000  # assumption: length kept for cooling, power and entry


def screen(key, rack_depth=1200, rack_width=800):
    s, cfg = VARIANTS[key], model.DATA["configurations"][key]
    n = cfg["nodes"]
    it_kw = n * (NODE["kw"] + NODE["aux_kw"])
    vetoes, conditions = [], []
    width_left = s["width"] - rack_depth - WITHDRAW_MM - REAR_MM
    if width_left < 0:
        if s["width"] - rack_depth - WITHDRAW_MM >= 0:
            conditions.append("rear service only through external doors")
        else:
            vetoes.append(f"cannot withdraw a node inside: {s['width'] - rack_depth} mm in front, {WITHDRAW_MM} mm needed")
    length_left = s["length"] - s["racks"] * rack_width - COOLING_END_MM
    if length_left < 0:
        vetoes.append(f"row is {-length_left} mm too long")
    if it_kw > cfg["design_kw"]:
        vetoes.append(f"IT peak {it_kw:.1f} kW exceeds design {cfg['design_kw']} kW")
    equipment = n * NODE["kg"] + s["racks"] * RACK_KG
    if s["payload"] and equipment > s["payload"]:
        vetoes.append("equipment exceeds payload")
    v = model.base_inputs()
    tariff = model.DATA["tariffs_usd_per_kwh"]["commercial"]
    upfront = model.cash_flows("owned", key, 0.5, tariff, v)[0]["total"]
    unit = model.unit_cost("owned", key, 0.5, tariff, v)["usd_per_1000_jobs"]
    colo = model.unit_cost("colocation", key, 0.5, tariff, v)["usd_per_1000_jobs"]
    transverse = None
    if key in TRANSVERSE_RACKS:
        per_rack = math.ceil(n / TRANSVERSE_RACKS[key])
        transverse = (f"conditional, {TRANSVERSE_CONDITION}" if per_rack <= 2
                      else f"rejected: {TRANSVERSE_RACKS[key]} rack positions would need {per_rack} nodes per rack")
    return {"name": s["name"], "transverse_layout": transverse, "nodes": n, "racks": s["racks"], "nodes_per_rack": math.ceil(n / s["racks"]),
            "it_peak_kw": round(it_kw, 1), "heat_design_kw": round(n * (NODE["heat_kw"] + NODE["aux_kw"]), 1),
            "airflow_m3_s": round(n * NODE["kw"] * NODE["cfm_per_kw"] * 0.000471947, 2),
            "it_equipment_kg": round(equipment), "width_left_mm": width_left, "length_left_mm": length_left,
            "capacity_share_lost_with_one_node": round(1 / n, 3),
            "upfront_usd": round(upfront), "owned_usd_per_1000_jobs_50pct": round(unit, 2),
            "premium_over_colocation": round(unit / colo - 1, 3),
            "longitudinal_vetoes": vetoes, "conditions": conditions}


def results():
    return {"rack 1200 mm deep": {k: screen(k, 1200) for k in VARIANTS},
            "rack 1100 mm deep": {k: screen(k, 1100) for k in VARIANTS}}


if __name__ == "__main__":
    text = json.dumps(results(), indent=1) + "\n"
    (HERE / "variants-results.json").write_text(text)
    print(text)
