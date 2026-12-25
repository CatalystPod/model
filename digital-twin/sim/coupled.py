#!/usr/bin/env python3
"""Three coupled synthetic scenarios with analytic checks (CP-H3).

Each domain model sees only exchanged scalars, as separate solvers would.
Every output says 'simulated' and 'uncorrelated'. Standard library only.
"""
import hashlib, json, math, random, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
from twin.units import UNITS  # noqa: E402

EXPECTED_UNITS = {"source_voltage": "V", "loop_resistance": "Ohm", "it_power_ref": "kW", "it_leakage_per_k": "K-1", "reference_temperature": "Cel",
                  "facility_water": "Cel", "coolant_flow": "L/min", "exchanger_ua": "W/K", "pump_power": "kW", "loop_heat_capacity": "MJ/K",
                  "initial_temperature": "Cel", "limit_temperature": "Cel", "battery_energy_usable": "kW.h", "conversion_efficiency": "1",
                  "room_heat": "kW", "air_heat_capacity": "kJ/K", "mass_heat_capacity": "kJ/K", "air_mass_conductance": "kW/K"}
RHO, CP = 997.0, 4180.0  # water near 25 Cel, kg/m3 and J/(kg.K); taken as constant


def read(name):
    raw = (ROOT / "scenarios" / f"{name}.json").read_bytes()
    sc = json.loads(raw)
    sc["sha256"] = hashlib.sha256(raw).hexdigest()
    return sc


def values(sc):
    for k, v in sc["inputs"].items():  # refuse, never convert silently
        if v.get("unit") not in UNITS or v["unit"] != EXPECTED_UNITS[k]:
            raise ValueError(f"{k}: expected {EXPECTED_UNITS[k]}, got {v.get('unit')}")
    return {k: v["value"] for k, v in sc["inputs"].items()}


# ---- S1: three models, fixed-point coupling ----
def feeder(v_source, r, p):
    """Voltage at a constant-power load. Raises when no operating point exists."""
    disc = v_source ** 2 - 4 * r * p
    if disc < 0:
        raise ValueError("no solution: load exceeds the feeder's maximum power transfer")
    v = (v_source + math.sqrt(disc)) / 2
    return v, (p / v) ** 2 * r


def it_load(p_ref, k, t_ref, t_coolant):
    return p_ref * (1 + k * (t_coolant - t_ref))


def loop(heat, t_facility, ua, flow_lpm):
    """Mean coolant temperature for a sink at constant temperature, and the loop rise."""
    mcp = flow_lpm / 60000 * RHO * CP
    return t_facility + heat / ua, heat / mcp


def s1(x, tol=1e-9, limit=200):
    p_ref, pump = x["it_power_ref"] * 1e3, x["pump_power"] * 1e3
    temp, history = x["reference_temperature"], []
    for _ in range(limit):
        p_it = it_load(p_ref, x["it_leakage_per_k"], x["reference_temperature"], temp)
        new, rise = loop(p_it + pump, x["facility_water"], x["exchanger_ua"], x["coolant_flow"])
        history.append(abs(new - temp))
        temp = new
        if history[-1] < tol:
            break
    else:
        raise RuntimeError("fixed point did not converge")
    volts, loss = feeder(x["source_voltage"], x["loop_resistance"], p_it + pump)
    # Residual uses the last exchanged values, so lagged data would show up here.
    electrical_in = x["source_voltage"] * (p_it + pump) / volts
    rejected = x["exchanger_ua"] * (temp - x["facility_water"])
    return {"it_power_W": p_it, "coolant_mean_Cel": temp, "coolant_rise_K": rise, "load_voltage_V": volts, "feeder_loss_W": loss,
            "source_power_W": electrical_in, "iterations": len(history), "energy_residual_relative": abs(electrical_in - loss - rejected) / electrical_in}


def s1_exact(x):
    """Eliminate the coupling by hand: T = Tf + (P0(1+k(T-Tr)) + Pp)/UA is linear in T."""
    p0, k, ua = x["it_power_ref"] * 1e3, x["it_leakage_per_k"], x["exchanger_ua"]
    return (x["facility_water"] + (p0 * (1 - k * x["reference_temperature"]) + x["pump_power"] * 1e3) / ua) / (1 - p0 * k / ua)


# ---- S2: electrical and thermal models exchanging once per macro step ----
def s2(x, horizon, dt, iterate):
    c, p0, k, t0 = x["loop_heat_capacity"] * 1e6, x["it_power_ref"] * 1e3, x["it_leakage_per_k"], x["initial_temperature"]
    temp, absorbed, supplied = t0, 0.0, 0.0
    for _ in range(round(horizon / dt)):
        p_start = p_end = it_load(p0, k, t0, temp)
        new = temp + p_start * dt / c
        while iterate:  # trapezoidal exchange iterated to agreement
            p_end = it_load(p0, k, t0, new)
            again = temp + 0.5 * (p_start + p_end) * dt / c
            done, new = abs(again - new) < 1e-12, again
            if done:
                break
        # Each side books energy from its own view of the step, so a lagged exchange shows up as a residual.
        absorbed += c * (new - temp)
        supplied += 0.5 * (p_start + it_load(p0, k, t0, new)) * dt
        temp = new
    return {"temperature_Cel": temp, "battery_drawn_kWh": supplied / x["conversion_efficiency"] / 3.6e6,
            "exchange_residual_relative": abs(supplied - absorbed) / supplied}


def s2_exact(x, time):
    c, p0, k, t0 = x["loop_heat_capacity"] * 1e6, x["it_power_ref"] * 1e3, x["it_leakage_per_k"], x["initial_temperature"]
    return t0 + (math.expm1(k * p0 * time / c) / k if k else p0 * time / c)


def s2_times(x):
    """Time to the temperature limit and to an empty battery, closed form."""
    c, p0, k, t0 = x["loop_heat_capacity"] * 1e6, x["it_power_ref"] * 1e3, x["it_leakage_per_k"], x["initial_temperature"]
    invert = lambda rise: c / (k * p0) * math.log1p(k * rise) if k else c * rise / p0
    rise_at_empty = x["battery_energy_usable"] * 3.6e6 * x["conversion_efficiency"] / c
    return {"time_to_limit_s": invert(x["limit_temperature"] - t0), "time_to_empty_s": invert(rise_at_empty)}


# ---- S3: room air and equipment mass as two models exchanging temperatures ----
def s3(x, horizon, dt, iterate):
    q, ca, cm, h, t0 = (x[k] for k in ("room_heat", "air_heat_capacity", "mass_heat_capacity", "air_mass_conductance", "initial_temperature"))
    solve = lambda c, own, other, src: (own + (src + h * (other - own / 2)) * dt / c) / (1 + h * dt / (2 * c))  # trapezoidal in its own temperature
    air = mass = t0
    lost = gained = 0.0
    for _ in range(round(horizon / dt)):
        see_mass, see_air = mass, air  # mean of the other side over the step; lagged = value at the start
        while True:
            a, m = solve(ca, air, see_mass, q), solve(cm, mass, see_air, 0)
            new = ((mass + m) / 2, (air + a) / 2)
            done = not iterate or abs(new[0] - see_mass) + abs(new[1] - see_air) < 1e-12
            if done:
                break
            see_mass, see_air = new
        lost += h * ((air + a) / 2 - see_mass) * dt
        gained += h * (see_air - (mass + m) / 2) * dt
        air, mass = a, m
    return {"air_Cel": air, "mass_Cel": mass, "exchange_residual_relative": abs(lost - gained) / (q * horizon)}


def s3_exact(x, time):
    """Total energy plus a decaying equation for the air-to-mass difference."""
    q, ca, cm, h, t0 = (x[k] for k in ("room_heat", "air_heat_capacity", "mass_heat_capacity", "air_mass_conductance", "initial_temperature"))
    tau = 1 / (h * (1 / ca + 1 / cm))
    gap = q * tau / ca * -math.expm1(-time / tau)
    return t0 + (q * time + cm * gap) / (ca + cm)


def s3_times(x):
    """Air rises steadily, so bisection between the two limiting cases finds the time."""
    rise = x["limit_temperature"] - x["initial_temperature"]
    lo = x["air_heat_capacity"] * rise / x["room_heat"]
    hi = lo + x["mass_heat_capacity"] * rise / x["room_heat"]
    limits = {"air_only_s": lo, "perfect_contact_s": hi}
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if s3_exact(x, mid) < x["limit_temperature"] else (lo, mid)
    return {"time_to_limit_s": hi, **limits}


def spread(sc, fn, n=4000, seed=20261225):
    """Independent uniform sampling over the stated half-widths; 2.5/50/97.5 percentiles."""
    rng, rows = random.Random(seed), []
    for _ in range(n):
        rows.append(fn({k: v["value"] + rng.uniform(-1, 1) * v.get("uncertainty", 0) for k, v in sc["inputs"].items()}))
    return {key: [round(sorted(r[key] for r in rows)[int(q * (n - 1))], 3) for q in (0.025, 0.5, 0.975)] for key in rows[0]}


def result(sc, outputs, checks, bands):
    return {"scenario": sc["id"], "scenario_revision": sc["revision"], "scenario_sha256": sc["sha256"], "models": sc["models"],
            "evidence_class": "simulated", "correlation": "uncorrelated", "outputs": outputs, "uncertainty_p2.5_p50_p97.5": bands,
            "checks": {k: {"value": v, "limit": lim, "pass": lim[0] <= v <= lim[1]} for k, (v, lim) in checks.items()}}


def run():
    a = read("s1_feeder_loop"); x = values(a); th = a["thresholds"]
    r = s1(x, th["fixed_point_K"]); exact = s1_exact(x)
    ra = result(a, r, {"analytic_relative": (abs(r["coolant_mean_Cel"] / exact - 1), [0, th["analytic_relative"]]),
                       "energy_residual_relative": (r["energy_residual_relative"], [0, th["energy_residual_relative"]])},
                spread(a, lambda v: {k: s1(v)[k] for k in ("coolant_mean_Cel", "load_voltage_V", "feeder_loss_W")}))
    b = read("s2_loss_of_rejection"); x = values(b); th = b["thresholds"]; end = b["horizon_s"]; ref = s2_exact(x, end)
    err = {m: [abs(s2(x, end, dt, m == "iterated")["temperature_Cel"] - ref) for dt in b["macro_steps_s"]] for m in ("lagged", "iterated")}
    order = {m: math.log2(e[-2] / e[-1]) for m, e in err.items()}
    fine = s2(x, end, b["macro_steps_s"][-1], True)
    rb = result(b, {**fine, "analytic_Cel": ref, "error_K_by_step": err,
                    "lagged_exchange_residual": s2(x, end, b["macro_steps_s"][-1], False)["exchange_residual_relative"], "steps_s": b["macro_steps_s"], **s2_times(x)},
                {"temperature_error_K": (err["iterated"][-1], [0, th["temperature_error_K"]]), "order_lagged": (order["lagged"], th["order_lagged"]),
                 "order_iterated": (order["iterated"], th["order_iterated"]), "exchange_residual_relative": (fine["exchange_residual_relative"], [0, th["exchange_residual_relative"]])},
                spread(b, s2_times))
    c = read("s3_room_air"); x = values(c); th = c["thresholds"]; end = c["horizon_s"]; ref = s3_exact(x, end)
    err = {m: [abs(s3(x, end, dt, m == "iterated")["air_Cel"] - ref) for dt in c["macro_steps_s"]] for m in ("lagged", "iterated")}
    order = {m: math.log2(e[-2] / e[-1]) for m, e in err.items()}
    fine = s3(x, end, c["macro_steps_s"][-1], True)
    rc = result(c, {**fine, "analytic_Cel": ref, "error_K_by_step": err, "steps_s": c["macro_steps_s"],
                    "lagged_exchange_residual": s3(x, end, c["macro_steps_s"][-1], False)["exchange_residual_relative"], **s3_times(x),
                    "time_to_limit_by_conductance_s": {str(h): s3_times({**x, "air_mass_conductance": h})["time_to_limit_s"] for h in c["conductance_sweep_kW_per_K"]}},
                {"temperature_error_K": (err["iterated"][-1], [0, th["temperature_error_K"]]), "order_lagged": (order["lagged"], th["order_lagged"]),
                 "order_iterated": (order["iterated"], th["order_iterated"]), "exchange_residual_relative": (fine["exchange_residual_relative"], [0, th["exchange_residual_relative"]])},
                spread(c, s3_times))
    return [ra, rb, rc]


if __name__ == "__main__":
    res = run()
    (ROOT / "results.json").write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps(res, indent=1))
    sys.exit(not all(c["pass"] for r in res for c in r["checks"].values()))
