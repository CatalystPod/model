"""Second-site and six-module economics, shared utility limits and correlated failures.

Run: python economics/expansion.py   (rewrites economics/expansion-results.json)
"""
import json
import math
from pathlib import Path

try:
    from economics import model
except ImportError:
    import model

OUT = Path(__file__).with_name("expansion-results.json")
PEAK_FACTOR = 1.54  # preliminary #12: air-cooled GPU, rear door, Phoenix; Chicago is 1.46. Excludes battery recharge


def modules_within_utility(limit_kw, design_it_kw):
    return math.floor(limit_kw / (design_it_kw * PEAK_FACTOR) + 1e-9)


def capacity_states(n, unavailability, common_share):
    """P(k modules up). A common cause takes down all modules; the rest fail independently."""
    common, single = unavailability * common_share, unavailability * (1 - common_share)
    p = [(1 - common) * math.comb(n, k) * (1 - single) ** k * single ** (n - k) for k in range(n + 1)]
    p[0] += common
    return p


def mtbf_lower_bound(hours, failures, confidence=0.9):
    """One-sided lower bound on MTBF for a constant failure rate and time-terminated observation."""
    lo, hi = 0.0, 1000.0
    for _ in range(100):
        m = (lo + hi) / 2
        cdf = sum(math.exp(-m) * m ** k / math.factorial(k) for k in range(failures + 1))
        lo, hi = (m, hi) if cdf > 1 - confidence else (lo, m)
    return hours / hi


def results():
    v = model.base_inputs()
    tariff = model.DATA["tariffs_usd_per_kwh"]["commercial"]
    out = {"unit_cost_usd_per_1000_jobs": {}}
    for config in ("edge-3", "20ft-6"):
        block = {}
        for u in (0.5, 0.8):
            one = model.unit_cost("owned", config, u, tariff, v)["usd_per_1000_jobs"]
            two = model.unit_cost("owned", config, u, tariff, v, modules=2)["usd_per_1000_jobs"]
            six = model.unit_cost("owned", config, u, tariff, v, modules=6)["usd_per_1000_jobs"]
            block[f"{u:.0%}"] = {
                "one module": round(one, 3), "two modules, one site": round(two, 3),
                "second separate site": round(one, 3), "six modules, one site": round(six, 3),
                "six modules, half the demand arrives": round(
                    model.unit_cost("owned", config, u / 2, tariff, v, modules=6)["usd_per_1000_jobs"], 3),
                "colocation, six-module volume": round(
                    model.unit_cost("colocation", config, u, tariff, v, modules=6)["usd_per_1000_jobs"], 3),
                "managed, six-module volume": round(
                    model.unit_cost("managed", config, u, tariff, v, modules=6)["usd_per_1000_jobs"], 3)}
        out["unit_cost_usd_per_1000_jobs"][config] = block
    out["modules_supported_by_utility"] = {
        f"{limit} kW supply": {c: modules_within_utility(limit, model.DATA["configurations"][c]["design_kw"])
                               for c in ("edge-3", "20ft-6", "40ft-12")} for limit in (100, 250, 500, 1000)}
    out["six_module_availability"] = {}
    for share in (0.0, 0.1, 0.5):
        p = capacity_states(6, 1 - v["owned_availability"], share)
        out["six_module_availability"][f"common-cause share {share:.0%}"] = {
            "all six up": round(p[6], 5), "at least five up": round(p[5] + p[6], 6), "total loss": round(p[0], 6),
            "total loss hours per year": round(p[0] * model.HOURS, 2)}
    out["mtbf_lower_bound_hours_90pct"] = {
        f"{days} days, {f} failures": round(mtbf_lower_bound(days * 24, f)) for days in (90, 180, 365, 420) for f in (0, 1, 2)}
    return out


if __name__ == "__main__":
    OUT.write_text(json.dumps(results(), indent=1) + "\n")
    print(OUT.read_text())
