"""Cost per accepted job for owned modules, colocation and managed compute.

Run: python economics/model.py   (rewrites economics/results.json and economics/results.md)

Utilization is offered demand as a share of *service capacity*: all nodes except the reserve node.
Unit cost = present value of costs less residuals / present value of accepted jobs.
"""
import json
from pathlib import Path

HERE = Path(__file__).parent
DATA = json.loads((HERE / "assumptions.json").read_text())
HOURS = 8760
ALTERNATIVES = ("owned", "colocation", "managed")


def base_inputs(**overrides):
    values = {k: v["base"] for k, v in DATA["values"].items()}
    unknown = set(overrides) - set(values)
    if unknown:
        raise KeyError(f"unknown inputs: {sorted(unknown)}")
    return {**values, **overrides}


def ramped(utilization, year, v):
    return utilization * (v["ramp"][year - 1] if year <= len(v["ramp"]) else 1.0)


def jobs_per_node_year(v):
    return v["benchmark_tokens_per_s"] * v["field_derate"] / v["tokens_per_job"] * 3600 * HOURS


def it_energy_kwh(nodes, busy_fraction, v):
    """Idle draw is always paid. busy_fraction is the mean over all installed nodes."""
    span = v["node_full_fraction"] - v["node_idle_fraction"]
    node_kw = v["node_max_kw"] * (v["node_idle_fraction"] + span * busy_fraction)
    return nodes * (node_kw + v["auxiliary_it_kw_per_node"]) * HOURS


def cash_flows(alternative, config, utilization, tariff, v, modules=1):
    """Yearly rows from 0 to the horizon, itemised. Costs positive, residuals negative."""
    cfg = DATA["configurations"][config] if isinstance(config, str) else config
    nodes = cfg["nodes"] * modules
    serving = (cfg["nodes"] - cfg["reserve_nodes"]) * modules
    horizon, life = v["horizon_years"], v["it_life_years"]
    availability = v[{"owned": "owned_availability", "colocation": "colo_availability",
                      "managed": "managed_availability"}[alternative]]
    it_price = nodes * (v["node_price"] + v["network_storage_per_node"])
    module_cost = cfg["design_kw"] * v["module_cost_per_kw"] * cfg["module_factor"] * modules
    extra = 1 + v["added_module_share"] * (modules - 1)  # later modules reuse part of the site and staff
    rows = []
    for year in range(horizon + 1):
        c = {}
        offered = 0.0
        if year:
            offered = serving * jobs_per_node_year(v) * ramped(utilization, year, v)
        accepted = offered * availability * v["accepted_fraction"]
        if alternative != "managed":
            if year % life == 0 and year < horizon:
                c["it_equipment"] = it_price
            if year and year % life == 0:
                c["it_residual"] = -it_price * v["it_residual"]
                c["it_disposal"] = nodes * v["it_disposal_per_node"]
            if year:
                busy = ramped(utilization, year, v) * serving / nodes
                pue = v["owned_pue"] if alternative == "owned" else v["colo_pue"]
                c["electricity"] = it_energy_kwh(nodes, busy, v) * pue * tariff
                c["it_support_and_spares"] = it_price * v["it_support_rate"]
        if alternative == "owned":
            works = v["site_works"] * cfg["site_factor"] * extra
            if year == 0:
                c["module"] = module_cost
                c["site_works"] = works
                c["engineering_and_contingency"] = (module_cost + works) * v["engineering_rate"]
            else:
                c["maintenance"] = module_cost * v["facility_maintenance_rate"]
                c["insurance"] = (module_cost + it_price) * v["insurance_rate"]
                c["land"] = v["land_per_year"] * extra
                c["connectivity"] = v["connectivity_per_year"]
                c["staff"] = v["owned_fte"] * extra * v["fte_cost"]
            if year == horizon:
                c["facility_residual"] = -module_cost * v["facility_residual"]
        elif alternative == "colocation":
            if year == 0:
                c["setup"] = v["colo_setup"]
            else:
                contracted = nodes * (v["node_max_kw"] + v["auxiliary_it_kw_per_node"])
                c["space_and_power_capacity"] = contracted * v["colo_rate"] * 12
                c["connectivity"] = v["colo_connectivity_per_year"]
                c["staff"] = v["colo_fte"] * extra * v["fte_cost"]
        elif year:
            node_hours = offered / jobs_per_node_year(v) * HOURS / v["managed_packing"]
            price = v["managed_gpu_hour"] * (1 + v["managed_price_trend"]) ** (year - 1)
            compute = node_hours * v["gpus_per_node"] * price
            c["compute"] = compute
            c["storage_egress_support"] = compute * v["managed_extras_rate"]
            c["staff"] = v["managed_fte"] * v["fte_cost"]
        rows.append({"year": year, "costs": c, "total": sum(c.values()), "accepted_jobs": accepted})
    return rows


def summarize(rows, rate):
    def pv(key):
        return sum(r[key] / (1 + rate) ** r["year"] for r in rows)
    cost, jobs = pv("total"), pv("accepted_jobs")
    return {"pv_cost": cost, "pv_accepted_jobs": jobs,
            "usd_per_1000_jobs": None if jobs <= 0 else 1000 * cost / jobs,
            "status": "undefined: no accepted jobs" if jobs <= 0 else "ok"}


def unit_cost(alternative, config, utilization, tariff, v, **kw):
    return summarize(cash_flows(alternative, config, utilization, tariff, v, **kw), v["discount_rate"])


def break_even(a, b, config, tariff, v, **kw):
    """Lowest utilization in (0, 1] at which a costs no more than b, or None if they never cross."""
    def gap(u):
        return unit_cost(a, config, u, tariff, v, **kw)["usd_per_1000_jobs"] - \
            unit_cost(b, config, u, tariff, v, **kw)["usd_per_1000_jobs"]
    grid = [i / 200 for i in range(1, 201)]
    for lo, hi in zip([None] + grid, grid):
        if gap(hi) <= 0:
            if lo is None:
                return hi
            for _ in range(40):
                mid = (lo + hi) / 2
                lo, hi = (lo, mid) if gap(mid) <= 0 else (mid, hi)
            return round(hi, 4)
    return None


def parity_colo_rate(config, utilization, tariff, v):
    """Colocation rate (USD per kW-month) at which owned and colocated cost the same. Cost is linear in the rate."""
    owned = unit_cost("owned", config, utilization, tariff, v)["usd_per_1000_jobs"]
    at = [unit_cost("colocation", config, utilization, tariff, {**v, "colo_rate": r})["usd_per_1000_jobs"] for r in (0, 100)]
    return 100 * (owned - at[0]) / (at[1] - at[0])


def desk_cost(config, utilization, tariff, v, sites):
    """Owned unit cost when the all-hours desk is shared by this many one-module sites."""
    staffed = {**v, "owned_fte": v["owned_fte"] + v["desk_fte"] / sites}
    return unit_cost("owned", config, utilization, tariff, staffed)["usd_per_1000_jobs"]


def workload_point(jobs_per_day, config, tariff, v):
    """Cost at a workload card's demand floor, given as accepted jobs per day."""
    cfg = DATA["configurations"][config]
    u = jobs_per_day * 365 / v["accepted_fraction"] / ((cfg["nodes"] - cfg["reserve_nodes"]) * jobs_per_node_year(v))
    return {"utilization": round(u, 3),
            **{a: round(unit_cost(a, config, u, tariff, v)["usd_per_1000_jobs"], 2) for a in ALTERNATIVES}}


def sensitivity(config, utilization, tariff):
    """One input at a time: owned minus managed, USD per 1,000 accepted jobs."""
    def gap(v):
        return unit_cost("owned", config, utilization, tariff, v)["usd_per_1000_jobs"] - \
            unit_cost("managed", config, utilization, tariff, v)["usd_per_1000_jobs"]
    rows = []
    for key, spec in DATA["values"].items():
        if "low" in spec and "high" in spec and key != "desk_fte":
            low, high = gap(base_inputs(**{key: spec["low"]})), gap(base_inputs(**{key: spec["high"]}))
            rows.append({"input": key, "at_low": round(low, 3), "at_high": round(high, 3),
                         "sign_changes": (low <= 0) != (high <= 0)})
    return sorted(rows, key=lambda r: -abs(r["at_high"] - r["at_low"]))


def max_mean_utilization(peak_to_mean, peak_cap):
    """Mean utilization available if peak demand must stay under peak_cap of service capacity."""
    return peak_cap / peak_to_mean


def results():
    v = base_inputs()
    tariffs = {k: t for k, t in DATA["tariffs_usd_per_kwh"].items() if k != "source"}
    out = {"cases": {}, "break_even": {}}
    for config in DATA["configurations"]:
        out["cases"][config] = {
            f"{alt} | {u:.0%} | {name}": round(unit_cost(alt, config, u, t, v)["usd_per_1000_jobs"], 3)
            for alt in ALTERNATIVES for u in DATA["utilization_cases"] for name, t in tariffs.items()}
        out["break_even"][config] = {
            f"{a} vs {b} | {name}": break_even(a, b, config, t, v)
            for a, b in (("owned", "managed"), ("colocation", "managed"), ("owned", "colocation"))
            for name, t in tariffs.items()}
    out["colocation_rate_at_parity_usd_kw_month"] = {
        c: round(parity_colo_rate(c, 0.5, tariffs["commercial"], v)) for c in DATA["configurations"]}
    out["workload_demand_floors_edge"] = {name: workload_point(n, "edge-3", tariffs["commercial"], v)
                                          for name, n in (("WL-01", 300000), ("WL-04", 1300000))}
    out["owned_with_shared_desk_50pct"] = {
        c: {str(n): round(desk_cost(c, 0.5, tariffs["commercial"], v, n), 2) for n in (1, 5, 20, 100)}
        for c in ("edge-3", "20ft-6")}
    out["zero_demand"] = {alt: unit_cost(alt, "edge-3", 0.0, tariffs["commercial"], v)["status"] for alt in ALTERNATIVES}
    out["sensitivity_edge_50pct_commercial"] = sensitivity("edge-3", 0.5, tariffs["commercial"])
    upfront = cash_flows("owned", "edge-3", 0.5, tariffs["commercial"], v)[0]
    out["owned_edge_upfront_usd"] = {k: round(x) for k, x in upfront["costs"].items()}
    out["owned_edge_year5plus1_usd"] = {
        k: round(x) for k, x in cash_flows("owned", "edge-3", 0.5, tariffs["commercial"], v)[6]["costs"].items()}
    out["peak_limited_mean_utilization"] = {f"peak/mean {p}": round(max_mean_utilization(p, 0.7), 3) for p in (1.2, 2, 3, 5)}
    return out


def markdown(r):
    lines = ["<!-- Generated by economics/model.py. Do not edit. -->", "# Economics results", "",
             "USD per 1,000 accepted jobs (500 output tokens each). Constant prices, December 2026.", ""]
    for config, cases in r["cases"].items():
        lines += [f"## {DATA['configurations'][config]['label']}", "",
                  "| Utilization | Tariff | Owned | Colocation | Managed |", "|---|---|---|---|---|"]
        for u in DATA["utilization_cases"]:
            for t in ("industrial", "commercial"):
                cells = " | ".join(f"{cases[f'{a} | {u:.0%} | {t}']:.2f}" for a in ALTERNATIVES)
                lines.append(f"| {u:.0%} | {t} | {cells} |")
        lines += ["", "Break-even utilization:", ""]
        for name, x in r["break_even"][config].items():
            lines.append(f"- {name}: {'no crossing up to 100%' if x is None else format(x, '.1%')}")
        lines.append("")
    lines += ["## Colocation price at which an owned module breaks even", "",
              f"At 50% utilization and the commercial tariff. The model assumes {base_inputs()['colo_rate']} USD per kW-month.", ""]
    lines += [f"- {DATA['configurations'][c]['label']}: {x} USD per kW-month"
              for c, x in r["colocation_rate_at_parity_usd_kw_month"].items()] + [""]
    lines += ["## All-hours operations desk", "",
              "Owned cost at 50% utilization, commercial tariff, with the desk shared by one-module sites. "
              "The tables above leave the desk out.", "", "| Sites sharing the desk | " +
              " | ".join(DATA["configurations"][c]["label"] for c in r["owned_with_shared_desk_50pct"]) + " |", "|---|---|---|"]
    lines += [f"| {n} | " + " | ".join(f"{x[n]:.2f}" for x in r["owned_with_shared_desk_50pct"].values()) + " |"
              for n in ("1", "5", "20", "100")] + [""]
    lines += ["## What moves the answer", "",
              "Owned minus managed for the compact edge module at 50% utilization, commercial tariff. "
              "Negative favours owned.", "", "| Input | At low | At high | Changes the winner |", "|---|---|---|---|"]
    for s in r["sensitivity_edge_50pct_commercial"]:
        lines.append(f"| `{s['input']}` | {s['at_low']:.2f} | {s['at_high']:.2f} | {'yes' if s['sign_changes'] else 'no'} |")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    r = results()
    (HERE / "results.json").write_text(json.dumps(r, indent=1) + "\n")
    (HERE / "results.md").write_text(markdown(r))
    print(markdown(r))
    print(json.dumps({k: r[k] for k in ("zero_demand", "owned_edge_upfront_usd", "owned_edge_year5plus1_usd",
                                        "peak_limited_mean_utilization")}, indent=1))
