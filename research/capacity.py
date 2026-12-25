"""Recalculate the historical capacity claims from first principles.

Run: python research/capacity.py   (rewrites research/capacity-results.json)
"""
import json
import math
from pathlib import Path

OUT = Path(__file__).with_name("capacity-results.json")
HOURS = 8760


def it_load_kw(watts, servers_per_rack=42, racks=22, containers=6):
    return watts * servers_per_rack * racks * containers / 1000


def units_needed(load_kw, rating_kw, redundancy="N", max_loading=0.8):
    """Distribution units needed for one load block. The rating is usable kW at the chosen boundary."""
    n = math.ceil(load_kw / (rating_kw * max_loading) - 1e-9)
    return {"N": n, "N+1": n + 1, "2N": 2 * n}[redundancy]


def site_peak(it_kw, cooling_kw, electrical_loss_kw, auxiliaries_kw, power_factor):
    """Coincident peak at the site supply. Built from loads, never from an annual PUE."""
    kw = it_kw + cooling_kw + electrical_loss_kw + auxiliaries_kw
    return {"kw": round(kw, 1), "kva": round(kw / power_factor, 1)}


def annual_energy_mwh(it_kw, mean_load_fraction, pue):
    it = it_kw * mean_load_fraction * HOURS / 1000
    return {"it_mwh": round(it, 1), "facility_mwh": round(it * pue, 1)}


def rack_fit(racks, rack_width, rack_depth, length=12032, width=2352, front=900, rear=600):
    """Plan-view screen in mm. Ignores doors, cooling, insulation and electrical space, so a pass is optimistic."""
    one = {"length_left": length - racks * rack_width, "width_left": width - rack_depth,
           "width_needed_for_aisles": front + rear}
    half = math.ceil(racks / 2)
    two = {"length_left": length - half * rack_width, "width_left": width - 2 * rack_depth,
           "width_needed_for_aisles": front + 2 * rear}
    for case in (one, two):
        case["fits"] = case["length_left"] >= 0 and case["width_left"] >= case["width_needed_for_aisles"]
    return {"one_row": one, "two_rows": two}


def results():
    container = it_load_kw(150, containers=1)
    site = it_load_kw(150)
    return {
        "historical": {"servers": 42 * 22 * 6, "racks": 22 * 6, "rack_kw": it_load_kw(150, racks=1, containers=1),
                       "container_kw": container, "six_container_kw": site},
        "server_power_sweep_kw": {str(w): {"rack": it_load_kw(w, racks=1, containers=1),
                                           "container": it_load_kw(w, containers=1),
                                           "six_containers": it_load_kw(w)} for w in (150, 300, 600, 782, 1000)},
        "peak_example": {"assumptions": {"cooling_kw": 249.5, "electrical_loss_kw": 58.2, "auxiliaries_kw": 16.6,
                                         "power_factor": 0.95,
                                         "basis": "30%, 7% and 2% of IT load. Illustrative assumptions, not a design"},
                         "site": site_peak(site, 249.5, 58.2, 16.6, 0.95)},
        "annual_energy": {f"load {f:.0%}, PUE {p}": annual_energy_mwh(site, f, p)
                          for f in (0.4, 0.7, 1.0) for p in (1.2, 1.52)},
        "immersion_600kw": {"ratio_to_historical": round(600 / site, 4), "kw_per_container_if_six": 100.0,
                            "containers_at_138_6_kw": round(600 / container, 2),
                            "servers_at_150_w": 4000, "servers_at_600_w": 1000},
        "distribution_units": {
            f"{load:g} kW block, {rating} kW units": {r: units_needed(load, rating, r) for r in ("N", "N+1", "2N")}
            for load, rating in ((6.3, 11), (6.3, 22), (138.6, 50), (138.6, 100), (600, 100), (600, 300),
                                 (831.6, 100), (831.6, 300))},
        "rack_fit_22": {f"{d} mm deep": rack_fit(22, 600, d) for d in (1100, 1200)},
        "mass_ceiling_kg_per_rack": round(26330 / 22, 0),
    }


if __name__ == "__main__":
    OUT.write_text(json.dumps(results(), indent=1) + "\n")
    print(OUT.read_text())
