#!/usr/bin/env python3
"""Compare the hand-written models with independent codes (CP-H3).

Agreement between two programs is verification, not physical validation.
Needs pandapower, scipy and pybamm. Writes results/solvers.json.
"""
import json, math, sys
from importlib.metadata import version
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from sim import coupled as m  # noqa: E402

import pandapower as pp
from scipy.integrate import solve_ivp


def feeder_check():
    sc = m.read("s1_feeder_loop"); x = m.values(sc); r = m.s1(x)
    # Balanced three-phase network whose phase circuit equals the single-phase model.
    net = pp.create_empty_network()
    kv = x["source_voltage"] * math.sqrt(3) / 1e3
    a, b = pp.create_bus(net, kv), pp.create_bus(net, kv)
    pp.create_ext_grid(net, a)
    pp.create_line_from_parameters(net, a, b, 1, x["loop_resistance"], 0.0, 0.0, 10)
    p = r["it_power_W"] + x["pump_power"] * 1e3
    pp.create_load(net, b, 3 * p / 1e6)
    pp.runpp(net, init="flat", numba=False, tolerance_mva=1e-10)  # DC start divides by the zero reactance
    v, loss = float(net.res_bus.vm_pu[b]) * x["source_voltage"], float(net.res_line.pl_mw.iloc[0]) * 1e6 / 3
    lim = sc["thresholds"]["independent_solver_relative"]
    d = max(abs(v / r["load_voltage_V"] - 1), abs(loss / r["feeder_loss_W"] - 1))
    return {"code": f"pandapower {version('pandapower')}", "load_voltage_V": v, "feeder_loss_W": loss, "worst_relative_difference": d, "limit": lim, "pass": d <= lim}


def thermal_check():
    sc = m.read("s2_loss_of_rejection"); x = m.values(sc); end = sc["horizon_s"]
    f = lambda _, y: [m.it_load(x["it_power_ref"] * 1e3, x["it_leakage_per_k"], x["initial_temperature"], y[0]) / (x["loop_heat_capacity"] * 1e6)]
    y = solve_ivp(f, (0, end), [x["initial_temperature"]], method="Radau", rtol=1e-10, atol=1e-10).y[0, -1]
    d = abs(y - m.s2(x, end, sc["macro_steps_s"][-1], True)["temperature_Cel"])
    return {"code": f"scipy {version('scipy')} Radau", "temperature_Cel": float(y), "difference_K": float(d), "limit": sc["thresholds"]["independent_solver_K"], "pass": bool(d <= sc["thresholds"]["independent_solver_K"])}


def room_check():
    sc = m.read("s3_room_air"); x = m.values(sc); end = sc["horizon_s"]
    q, ca, cm, h = (x[k] for k in ("room_heat", "air_heat_capacity", "mass_heat_capacity", "air_mass_conductance"))
    y = solve_ivp(lambda _, y: [(q - h * (y[0] - y[1])) / ca, h * (y[0] - y[1]) / cm], (0, end), [x["initial_temperature"]] * 2, method="Radau", rtol=1e-10, atol=1e-10).y[0, -1]
    d = abs(y - m.s3(x, end, sc["macro_steps_s"][-1], True)["air_Cel"])
    return {"code": f"scipy {version('scipy')} Radau", "air_Cel": float(y), "difference_K": float(d), "limit": sc["thresholds"]["independent_solver_K"], "pass": bool(d <= sc["thresholds"]["independent_solver_K"])}


def battery_validity():
    """S2 assumes a fixed usable energy. A cell model shows how far that holds.

    Energy is power x time: PyBaMM's own "Discharge energy" stays zero unless an
    option is set. The default IDAKLU backend stops at 36 W, CasADi does not.
    """
    import pybamm
    pybamm.set_logging_level("CRITICAL")
    rows = []
    for w in (2, 9, 18, 27, 36):
        sol = pybamm.Simulation(pybamm.lithium_ion.SPMe(), parameter_values=pybamm.ParameterValues("Chen2020"), solver=pybamm.CasadiSolver("safe"),
                                experiment=pybamm.Experiment([f"Discharge at {w} W until 2.5 V"])).solve()
        rows.append({"power_W": w, "energy_Wh": round(w * float(sol["Time [h]"].entries[-1]), 2)})
    return {"code": f"pybamm {version('pybamm')} SPMe, Chen2020 parameters, isothermal, new cell", "discharge": rows,
            "energy_relative_to_lowest_power": [round(r["energy_Wh"] / rows[0]["energy_Wh"], 3) for r in rows]}


out = {"evidence_class": "simulated", "correlation": "uncorrelated", "S1": feeder_check(), "S2": thermal_check(), "S3": room_check(), "battery_model_validity": battery_validity()}
(ROOT / "bench/results/solvers.json").write_text(json.dumps(out, indent=1) + "\n")
print(json.dumps(out, indent=1))
sys.exit(not (out["S1"]["pass"] and out["S2"]["pass"] and out["S3"]["pass"]))
