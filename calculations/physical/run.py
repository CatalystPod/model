"""Recompute everything, write outputs/, redraw figures and refresh generated tables in the documents.
Usage: python3 run.py [--check]   (--check fails if any committed file is stale)"""
import json, pathlib, re, sys
import figures
from physcalc import cooling as c, edge as ed, geometry as g, heatreuse as hr, loads as l, microgrid as m, power as p, storage as st, structure as s, tolerance as tl, transient as t
from physcalc.inputs import Inputs, manifest, register, sensitivity, sources, weather

REPO = pathlib.Path(__file__).resolve().parents[2]
OUT = pathlib.Path(__file__).resolve().parent / "outputs"
SITES = ("chicago", "phoenix", "tampa")

def f(v, d=1):
    if isinstance(v, bool): return "yes" if v else "no"
    if v is None: return "none"
    return f"{v:,.{d}f}" if isinstance(v, float) else str(v)

def table(head, rows):
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(f(x) if not isinstance(x, str) else x for x in r) + " |" for r in rows])

def compute(i):
    T, R = {}, {}
    # C1
    sv = g.survey(i); R["layouts"] = sv
    T["c1_layouts"] = table(["Enclosure", "Layout", "Racks", "Result", "First binding constraint", "Worst margin, mm"],
        [[r["enclosure"], r["layout"], r["racks"], "conditional" if r["feasible"] else "**rejected**", r["first_binding"] or "none", min(k["margin_mm"] for k in r["checks"])] for r in sv])
    R["historical_22"] = g.historical_22(i)
    T["c1_historic"] = table(["Test in the bare shell", "Need, mm", "Have, mm", "Margin, mm"], [[k["check"], k["need_mm"], k["have_mm"], k["margin_mm"]] for k in R["historical_22"]])
    env = {e: g.envelope(i, e) for e in g.ENCLOSURES}; R["net_envelopes"] = env
    T["c1_envelopes"] = table(["Enclosure", "Net length", "Net width", "Net height under services", "Door width", "Door height"], [[e, v["len"], v["wid"], v["hgt"], v["door_w"], v["door_h"]] for e, v in env.items()])
    pw = [g.purpose_width(i, n) for n in (1, 2)]; R["purpose_built"] = pw
    T["c1_purpose"] = table(["Rows", "Minimum inside width, mm", "Outside width, mm", "Road status (EU 96/53/EC)"], [[x["rows"], x["internal"], x["external"], g.road_class(x["external"])] for x in pw])
    fill = {u: g.rack_fill(i, u) for u in g.UNITS}; R["rack_fill"] = fill
    T["c1_fill"] = table(["Unit", "Units, no reserve", "Bound by", f"Units, {i('rack.reserve_u')}U reserve", "Bound by"], [[u, v["no_reserve"]["units"], v["no_reserve"]["bound"], v["reserve"]["units"], v["reserve"]["bound"]] for u, v in fill.items()])
    passage = env["c40hc"]["wid"] - 2 * i("rack.w")
    ex = g.extraction(i, "dgxb200", passage, "c40hc", turning=False); ext = g.extraction(i, "dgxb200", passage, "c40hc")
    R["extraction"] = dict(side_shift=ex, turning=ext)
    T["c1_extract"] = table(["Step (DGX B200, 142.4 kg)", "Need, mm", "Have, mm", "Margin, mm"], [[k["check"], k["need_mm"], k["have_mm"], k["margin_mm"]] for k in ex["steps"] + [ext["steps"][1]]])
    R["rack_scale"] = g.rack_scale(i, "c40hc")
    T["c1_rackscale"] = table(["GB200-class rack in 40 ft high cube", "Need, mm", "Have, mm", "Margin, mm"], [[k["check"], k["need_mm"], k["have_mm"], k["margin_mm"]] for k in R["rack_scale"]])
    sens = sensitivity(lambda j: min(k["margin_mm"] for k in g.one_row_long(j, "c40hc", rear="doors")["checks"]), ["clr.lining", "clr.handling", "rack.d", "clr.rear_cable", "clr.service", "clr.turn"], i)
    R["sens_rear_doors"] = sens
    T["c1_sens"] = table(["Input", "Worst margin at low, mm", "Worst margin at high, mm"], [[k, *v] for k, v in sens.items()])
    # C2
    gc = l.CASES["gpu_air"]; masses = [l.rack_mass(i, r) for r in [gc["schedule"]] * gc["racks"] + list(gc["extra"])]
    dry = s.ledger(i, masses); wet = s.ledger(i, masses, coolant_l=300)
    full = s.ledger(i, [i("rack.dynamic")] * 8, coolant_l=300, fit_kg=7000, plant_kg=5000); R["mass_bound"] = s.payload_check(i, full)
    unsupported = sum(k[1] for k in dry if "assumed" in k[0]) / sum(k[1] for k in dry); R["mass_assumed_share"] = unsupported
    cg = {k: s.cog(v) for k, v in (("dry", dry), ("service", wet))}; rx = {k: s.corner_reactions(i, v) for k, v in (("dry", dry), ("service", wet))}
    R["mass"] = {k: dict(cog=cg[k], reactions_kn=rx[k], payload=s.payload_check(i, v)) for k, v in (("dry", dry), ("service", wet))}
    T["c2_ledger"] = table(["Item", "Mass, kg", "x, m", "y, m", "z, m"], [[a, float(b), f(x, 2), f(y, 2), f(z, 2)] for a, b, x, y, z in wet])
    T["c2_states"] = table(["State", "Mass, kg", "CoG x, y, z, m", "Corner reactions, kN", "Sum, kN", "Margin to 30,480 kg"],
        [[k, cg[k]["mass_kg"], f"{cg[k]['x']:.2f}, {cg[k]['y']:.2f}, {cg[k]['z']:.2f}", ", ".join(f(v) for v in rx[k].values()), sum(rx[k].values()), R["mass"][k]["payload"]["margin_kg"]] for k in ("dry", "service")])
    heavy = {"42U at dynamic limit": (i("rack.dynamic"), i("rack.w"), i("rack.d")), "GB200-class rack": (i("gb200.mass"), i("gb200.w"), i("gb200.d"))}
    R["foot"] = {k: dict(**s.rack_foot_load(i, v[0]), pressure=s.footprint_pressure(*v)) for k, v in heavy.items()}
    T["c2_foot"] = table(["Rack", "Mass, kg", "Mean foot load, kN", "Uneven foot (x1.5 assumed), kN", "Footprint pressure, kPa"], [[k, float(heavy[k][0]), f(v["avg"], 2), f(v["uneven"], 2), v["pressure"]] for k, v in R["foot"].items()])
    # C3
    R["stacks"] = [tl.stack(n) for n in tl.STACKS]
    T["c3_stacks"] = table(["Assembly", "Nominal gap, mm", "Minimum, mm", "Worst case, mm", "RSS, mm", "Result"], [[x["name"], x["nominal"], x["minimum"], x["worst_case"], x["rss"], "accept" if x["ok_worst"] else "reject"] for x in R["stacks"]])
    # D1
    mods = {k: l.module(i, k) for k in l.CASES}; unc = {k: l.uncertainty(i, k) for k in l.CASES}; R["loads"] = {k: mods[k] | dict(range=unc[k]) for k in mods}
    T["d1_units"] = table(["Unit", "U", "Mass, kg", "Planning ceiling, W", "Evidence", "Representative, W", "Evidence"], [[u, i(f"{u}.u"), float(i(f"{u}.mass")), i(f"{u}.max_w"), register()[f"{u}.max_w"]["cls"], i(f"{u}.typ_w"), register()[f"{u}.typ_w"]["cls"]] for u in g.UNITS])
    T["d1_modules"] = table(["Case", "Racks", "Connected, kW", "Coincident peak, kW (range)", "Peak, kVA", "Average, kW (range)", "Annual IT energy, MWh", "Highest rack, kW", "Step or transient bound, kW"],
        [[k, v["racks"], v["connected_kw"], f"{v['peak_kw']:.1f} ({unc[k]['peak_kw'][0]:.0f} to {unc[k]['peak_kw'][1]:.0f})", v["peak_kva"], f"{v['avg_kw']:.1f} ({unc[k]['avg_kw'][0]:.0f} to {unc[k]['avg_kw'][1]:.0f})", v["annual_kwh"] / 1000, float(v["max_rack_kw"]), v["transient_kw"]] for k, v in mods.items()])
    R["historic"] = dict(full=l.historic(), derated=l.historic(reserve_u=i("rack.reserve_u")), feasible=l.historic(racks=8, reserve_u=i("rack.reserve_u")))
    T["d1_historic"] = table(["Arithmetic", "Total U", "kW at the historic 150 W/U", "kW at 250 W/U", "kW at 500 W/U"], [[n, a, *[a * w / 1000 for w in (float(i("hist.w_per_u")), 250.0, 500.0)]] for n, a in (("22 racks x 42U", R["historic"]["full"]["total_u"]), ("Six units of 22 racks x 42U", 6 * R["historic"]["full"]["total_u"]), ("22 racks x 38U (4U reserve)", R["historic"]["derated"]["total_u"]), ("8 racks x 38U (C1 layout B)", R["historic"]["feasible"]["total_u"]))])
    R["psu"] = l.psu_double_count(i)
    # D2, D4
    it = mods["gpu_air"]["peak_kw"]; R["budgets"] = [p.budget(i, a, it, state=z) for a in p.TOPOLOGIES for z in p.STATES]
    T["d2_budgets"] = table(["Topology", "State", "IT served", "UPS protected", "Utility, kW", "Utility, kVA", "Losses, kW", "Load per path, kW", "Path current, A", "Screening ampacity, A"],
        [[b["topology"], b["state"], b["served"], b["ups_protected"], b["utility_kw"], b["utility_kva"], b["losses_kw"], b["path_kw"], b["path_amps"], b["required_ampacity"]] for b in R["budgets"]])
    T["d2_meters"] = table(["Meter", "Position", "Owner", "Use"], p.METERS); T["d2_protection"] = table(["Boundary", "Device", "Owner"], p.PROTECTION)
    T["d2_missing"] = "\n".join(f"- {x}" for x in p.MISSING_UTILITY)
    sm = p.study_matrix(); R["studies"] = sm
    T["d4_matrix"] = table(["Study"] + list(p.MODES) + ["Missing inputs and owners"], [[k] + ["blocked"] * 4 + ["; ".join(dict.fromkeys(f"{n} ({o})" for r in sm if r["study"] == k for n, o in r["missing"]))] for k in p.STUDIES])
    # D3
    rows, seq = [], []
    for k, v in mods.items():
        ride = c.fan_kw(i, v["heat_kw"] - v["liquid_rack_kw"] * i("cap.d2c")) + v["heat_kw"] * i("pump.frac")
        cl = st.critical_load(i, v["peak_kw"], ride)
        for w in (5, 15):
            n = st.cabinets_for(i, cl["total"], w)
            a = [st.autonomy(i, cl["total"], w, x, e) for x in (n, n - 1) for e in (False, True)]
            rows.append([k, f(cl["total"]), w, n] + [x["runtime_min"] for x in a])
            for q, kw in st.SCENARIOS.items():
                o = st.outage(i, cl["total"], n, **kw); seq.append(dict(case=k, window=w, scenario=q, **o))
    R["autonomy"], R["outages"] = rows, seq
    T["d3_autonomy"] = table(["Case", "Critical load, kW", "Window, min", "Cabinets incl. one spare", "All strings, new, min", "All strings, end of life, min", "One lost, new, min", "One lost, end of life, min"], rows)
    T["d3_outage"] = table(["Scenario (15 min window, end of life)", "cpu", "gpu_air", "gpu_liquid"], [[q] + [f"{o['result']} (decision by {o['decision_s']/60:.1f} min)" for k in mods for o in seq if o["case"] == k and o["window"] == 15 and o["scenario"] == q] for q in st.SCENARIOS])
    R["nospare"] = st.outage(i, 190.0, 1)
    # E1
    wx = {k: weather(k) for k in SITES}; e1 = []
    for k, v in mods.items():
        cap = v["liquid_rack_kw"] or None
        for me in c.METHODS:
            ve, ho = c.vetoes(i, me, k, v["max_rack_kw"])
            for site in SITES:
                for ev in (False, True):
                    a = c.annual(i, me, v["peak_kw"], wx[site], ev, v["aux_kw"], cap); e1.append(dict(case=k, site=site, veto=ve, holds=ho, **a))
    R["cooling"] = e1
    ok = [a for a in e1 if not a["veto"]]
    T["e1_annual"] = table(["Case", "Method", "Climate", "Rejection", "Residual room air, kW", "PUE", "WUE withdrawal, L/kWh", "Trim hours, air / liquid", "Peak trim, kW"],
        [[a["case"], a["method"], a["site"], "evaporative" if a["evaporative"] else "dry", a["air_kw"], f(a["pue"], 2), f(a["wue"], 2), f"{a['chiller_hours']} / {a['liquid_chiller_hours']}", a["peak_chiller_kw"]] for a in ok])
    T["e1_veto"] = table(["Case", "Method", "Disposition", "Reason or hold"], [[k, me, "**rejected**" if c.vetoes(i, me, k, v["max_rack_kw"])[0] else "screened in", "; ".join(c.vetoes(i, me, k, v["max_rack_kw"])[0] or c.vetoes(i, me, k, v["max_rack_kw"])[1]) or "none beyond common holds"] for k, v in mods.items() for me in c.METHODS])
    bd = []
    for k, me in (("cpu", "contained air"), ("gpu_air", "rear-door exchanger"), ("gpu_liquid", "direct-to-chip")):
        v = mods[k]
        for site in ("chicago", "phoenix"):
            pk = next(a["peak_chiller_kw"] for a in e1 if a["case"] == k and a["method"] == me and a["site"] == site and not a["evaporative"])
            b = c.boundaries(i, me, v["peak_kw"], v["aux_kw"], pk, v["liquid_rack_kw"] or None)
            bd.append(dict(case=k, method=me, site=site, **b, site_peak_kw=b["final_sink"] * (1 + i("dry.fan")) / i("eff.xfmr")))
    R["boundaries"] = bd
    T["e1_boundaries"] = table(["Case and method", "IT", "Aux", "To liquid", "To room air", "Room fans", "Pumps", "UPS and distribution", "Peak trim compressor", "Final sink", "Utility peak"], [[f"{b['case']}, {b['method']}, {b['site']}", *[b[q] for q in ("it", "aux", "to_liquid", "to_room_air", "room_fans", "pumps", "ups_and_distribution", "compressor", "final_sink", "site_peak_kw")]] for b in bd])
    es = sensitivity(lambda j: c.annual(j, "contained air", mods["cpu"]["peak_kw"], wx["chicago"], False, mods["cpu"]["aux_kw"])["pue"], ["chil.carnot", "dry.app", "fan.kpa", "fan.eff", "hx.air", "sup.air", "eff.ups", "air.dt"], i)
    R["sens_pue"] = es; T["e1_sens"] = table(["Input", "PUE at low", "PUE at high"], [[k, f(v[0], 3), f(v[1], 3)] for k, v in es.items()])
    # E2
    pts = c.pump_points([115, 230, 345], i, (8, 12)); R["pump"] = pts
    T["e2_flow"] = table(["Heat, kW", "Rise, K", "Flow, L/min", "External drop, bar", "Heat check, kW", "Inside published maxima"], [[float(x["kw"]), float(x["dt"]), x["lpm"], f(x["bar"], 2), x["lpm"] / 60000 * i("liq.rho") * i("liq.cp") * x["dt"] / 1000, c.in_region(x)] for x in pts])
    R["one_pump"] = c.one_pump(i, 115, 12); lk = R["leak"] = c.leak(i, 115, 115, 10, 20, 10, 20, 17); R["leak_slow"] = c.leak(i, 115, 115, 10, 180, 60, 20, 17)
    T["e2_fail"] = table(["Failure", "Detection", "Isolation or action", "Result on stated assumptions"], [
        ["One of two pumps lost", "flow and differential pressure", "standby pump, then workload throttle", f"60% flow assumed: rise becomes {R['one_pump']['dt_at_full_heat']:.0f} K at full heat, or {R['one_pump']['heat_at_design_dt']:.0f} kW at design rise"],
        ["Leak 10 L/min, found in 20 s, isolated in 10 s", "leak rope, level", "rack valves close, rack power reduced", f"{lk['lost_l']:.0f} L lost, {'held by' if lk['tray_ok'] else 'overflows'} a 20 L tray; {lk['residual_kw']:.1f} kW residual heat to room air"],
        ["Same leak, found in 180 s, isolated in 60 s", "slow or failed sensor", "as above", f"{R['leak_slow']['lost_l']:.0f} L lost, {'held by' if R['leak_slow']['tray_ok'] else 'overflows'} a 20 L tray"]])
    # E3
    vol = env["c40hc"]["len"] * env["c40hc"]["wid"] * env["c40hc"]["hgt"] / 1e9 * 0.8; tr = []
    for k, v in mods.items():
        air = v["heat_kw"] - v["liquid_rack_kw"] * i("cap.d2c")
        row = [k, air]
        eq, s0, s1 = v["it_mass_kg"], i("sup.air"), i("lim.allow")
        row += [t.time_to_limit(i, air, vol, 0, s0, s1), t.two_node_time(i, air, vol, eq, s0, i("lim.air")), t.two_node_time(i, air, vol, eq, s0, s1), t.time_to_limit(i, air, vol, eq, s0, s1), t.buffer_l(i, air, 300, 6), eq]
        tr.append(row)
    R["transient"] = [dict(zip(("case", "air_kw", "air_only_s", "airflow_27_s", "airflow_30_s", "instant_30_s", "buffer_l", "equip_kg"), r)) for r in tr]
    T["e3_times"] = table(["Case", "Heat to room air, kW", "Air alone to 30 C, s", "Airflow-limited to 27 C, s", "**Airflow-limited to 30 C, s**", "Instant absorption to 30 C (best case), s", "Water buffer for 5 min at 6 K, L"], [[r[0], r[1], r[2], r[3], r[4], f(r[5], 0), f(r[6], 0)] for r in tr])
    T["e3_failures"] = table(["Failure", "Initial state", "Measure", "Abort when", "Reference limit"], [[x[q] for q in ("case", "initial", "measure", "abort", "reference")] for x in t.FAILURES])
    R["loop_time"] = t.loop_time(i, 115, 5); R["hot_inlet"] = {x: t.hot_inlet(i, i("sup.air"), x) for x in (0.05, 0.15, 0.5)}
    T["e3_recirc"] = table(["Hot-air recirculation", "Hottest inlet, C", "Room mean, C"], [[f"{a:.0%}", b["inlet"], b["room_mean"]] for a, b in R["hot_inlet"].items()])
    # D5
    man = manifest(); mg = []
    base_l = mods["gpu_air"]["avg_kw"]
    for site in ("chicago", "phoenix"):
        pue = next(a["pue"] for a in e1 if a["case"] == "gpu_air" and a["method"] == "rear-door exchanger" and a["site"] == site and not a["evaporative"])
        ld = [base_l * pue] * 8760; pv = m.pv_series(i, wx[site], man[site]["lat"], man[site]["lon"], man[site]["tz"]); o = m.worst_window(pv, 3); z = [0.0] * 8760; b = dict(bess_kwh=i("bess.kwh"), bess_kw=i("bess.kw"), refill_kw=25)
        for n, a in (("grid only", (z, {})), ("grid and standby", (z, dict(gen_kw=400))), ("grid, solar, storage", (pv, b)), ("solar, storage, permitted island", (pv, b | dict(island=True))), ("solar, storage, island, standby", (pv, b | dict(island=True, gen_kw=400)))):
            mg.append(dict(site=site, option=n, outage_start_hour=o.start, **m.simulate(i, ld, a[0], outage=o, **a[1])))
        mg.append(dict(site=site, option="island, refill uncontrolled", outage_start_hour=o.start, **m.simulate(i, ld, pv, outage=o, **(b | dict(island=True, refill_kw=None)))))
    R["microgrid"] = mg
    ref = {x["site"]: x for x in mg if x["option"] == "grid only"}
    T["d5_balance"] = table(["Site", "Option", "Import, MWh", "Curtailed, MWh", "Peak import, kW", "Unmet critical, kWh", "Generator fuel, L", "Operating CO2, t", "Break-even value per 0.10/kWh, per year"],
        [[x["site"], x["option"], x["imp"] / 1000, x["curt"] / 1000, x["peak_imp"], f(x["unmet_crit"], 0), f(x["fuel_l"], 0), x["kgco2e"] / 1000, f(m.breakeven_annual_cost(ref[x["site"]], x, 0.10), 0)] for x in mg])
    R["solar_check"] = {s: dict(tmy3=sum(h["ghi"] for h in wx[s]) / 1000, nasa=i(f"chk.ghi_{s}")) for s in ("chicago", "phoenix")}
    T["d5_solar"] = table(["Site", "TMY3 used here, kWh/m2 per year", "NASA POWER 2001 to 2025, kWh/m2 per year", "Difference"], [[s, f(v["tmy3"], 0), f(v["nasa"], 0), f"{v['tmy3'] / v['nasa'] - 1:+.1%}"] for s, v in R["solar_check"].items()])
    # E4
    hrr = {}
    for site in ("chicago", "phoenix"):
        for n, kw in (("adjacent space heating", dict(ua_kw_k=2.0, base_c=16, dhw_kw=0, need_c=55)), ("controlled agriculture", dict(ua_kw_k=3.0, base_c=18, dhw_kw=0, need_c=35))):
            hrr[f"{site}, {n}"] = hr.hourly_reuse(wx[site], mods["gpu_liquid"]["liquid_rack_kw"] * i("cap.d2c") * i("reuse.source_util"), supply_c=45, **kw)
    R["reuse"] = hrr
    T["e4_monthly"] = table(["Case (MWh)"] + "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split() + ["Year", "Share of source", "Heat-pump power"],
        [[f"{k}, {q}"] + [x[q] / 1000 for x in v["months"]] + [sum(x[q] for x in v["months"]) / 1000, f"{sum(x[q] for x in v['months']) / sum(x['source'] for x in v['months']):.0%}", sum(x["hp_kwh"] for x in v["months"]) / 1000 if q == "used" else ""] for k, v in hrr.items() for q in ("source", "demand", "used", "rejected")])
    wb = [a for a in e1 if a["evaporative"] and ((a["case"], a["method"]) in (("cpu", "contained air"), ("gpu_liquid", "direct-to-chip")))]
    T["e4_water"] = table(["Case", "Climate", "Withdrawal, m3/yr", "Consumption, m3/yr", "Discharge, m3/yr"], [[f"{a['case']}, {a['method']}", a["site"], a["withdrawal_l"] / 1000, a["consumption_l"] / 1000, a["discharge_l"] / 1000] for a in wb])
    hot = [(x, t.hot_inlet(i, i("sup.air"), x)["inlet"]) for x in (0.0, 0.05, 0.15, 0.5)]; lim = i("lim.allow"); eh = i("edge.heat_kw"); ev = ed.cooling_loss(i, eh)["volume_m3"]
    left = [[x, h] + [t.two_node_time(i, r[1], vol, r[7], h, lim) for r in tr] + [t.two_node_time(i, eh, ev, ed.mass(i)["it"], h, lim)] for x, h in hot]
    R["hot_start"] = dict(rows=left, max_recirc_allow=t.max_recirc(i, i("sup.air"), lim), max_recirc_recommended=t.max_recirc(i, i("sup.air"), i("lim.air")))
    T["e3_hotstart"] = table(["Hot-air recirculation", "Hottest inlet at the start, C"] + [f"{r[0]}, s to 30 C" for r in tr] + ["compact edge, s to 30 C"], [[f"{x[0]:.0%}", *x[1:]] for x in left])
    # compact edge
    sp6, sp8, em = ed.space(i), ed.space(i, 800), ed.mass(i); el = [ed.cooling_loss(i, h) for h in (30.6, i("edge.heat_kw"), 40.0)]
    mlo, mhi = (ed.mass(i.at(**{z: ["edge.fit_kg", "edge.plant_kg", "c20hc.tare"]}))["total"] for z in ("low", "high"))
    R["edge"] = dict(space_600=sp6, space_800=sp8, mass=em, mass_range=(mlo, mhi), cooling_loss=el)
    T["edge_space"] = table(["Rack width, mm", "Check", "Need, mm", "Have, mm", "Margin, mm"], [[w, k["check"], k["need_mm"], k["have_mm"], k["margin_mm"]] for w, x in ((600, sp6), (800, sp8)) for k in x["checks"]])
    T["edge_mass"] = table(["Item", "Mass, kg", "Basis"], [["shell", em["parts"]["shell"], "assumption"], ["two racks, three nodes", em["parts"]["racks"], "manufacturer, plus assumed accessories"], ["lining, trays, containment", float(em["parts"]["fit_out"]), "assumption"], ["power and cooling plant, no batteries", float(em["parts"]["plant"]), "assumption"], ["**total (range)**", f"{em['total']:,.0f} ({mlo:,.0f} to {mhi:,.0f})", "calculated"]])
    keys = dict(low=["fan.kpa", "pump.frac"], high=["fan.eff"]), dict(high=["fan.kpa", "pump.frac"], low=["fan.eff"])
    cs, clo, chi = ed.cooling_supply(i), ed.cooling_supply(i.at(**keys[0])), ed.cooling_supply(i.at(**keys[1])); rc = ed.ride_cases(i); R["edge"].update(cooling_supply=cs, cooling_supply_range=(clo["total"], chi["total"]), ride=rc)
    T["edge_supply"] = table(["Load that must stay powered", "Base, kW", "Range, kW"], [[n, f(cs[q], 1), f"{clo[q]:.1f} to {chi[q]:.1f}"] for n, q in (("room fans", "fans"), ("coolant pumps", "pumps"), ("**total**", "total"))])
    T["edge_ride"] = table(["Case", "Seconds", "Fan and pump energy, kWh", "Stored cooling at 6 K rise, L"], [[r["case"], f(r["seconds"], 0), f(r["kwh"], 2), f(r["buffer_l"], 0)] for r in rc])
    ad = ed.additions(i); R["edge"]["additions"] = ad
    T["edge_add"] = table(["Item", "Value"], [["Plant space after a 762 mm exit path, m3", ad["plant_free_m3"]], ["Stored water, L", f(ad["litres"], 0)], ["Tank installed volume, m3", f(ad["tank_m3"], 2)], ["Space left for all power and cooling plant, m3", ad["left_m3"]], ["Tank and water mass, kg", f(ad["tank_kg"], 0)], ["Module mass with full tank, kg", f(em["total"] + ad["tank_kg"], 0)], ["Battery-backed load, kW", ad["load_kw"]], ["Energy for 180 s, kWh", ad["kwh"]], ["Battery cabinets of the D3 class, including one spare", ad["cabinets"]]])
    T["edge_loss"] = table(["Module heat, kW", "One pass of room air, s", "Air alone to 30 C, s", "**Airflow-limited to 30 C, s**", "Instant absorption to 30 C (best case), s"], [[x["heat_kw"], x["pass_s"], x["air_only_s"], x["airflow_s"], x["mixed_s"]] for x in el])
    # envelopes
    T["env"], R["envelopes"] = envelopes(i, mods, unc, e1, sv, pw, R)
    return T, R, (dry, cg["dry"])

def envelopes(i, mods, unc, e1, sv, pw, R):
    reg = register(); E = []
    def add(k, base, lo, hi, u, cls, issue, hold): E.append(dict(id=k, base=base, low=lo, high=hi, unit=u, basis=cls, issue=issue, hold=hold, status="candidate, unreviewed"))
    for k, n in (("rack.w", "ENV-RACK-WIDTH"), ("rack.d", "ENV-RACK-DEPTH"), ("rack.h", "ENV-RACK-HEIGHT")): add(n, reg[k]["base"], reg[k]["low"], reg[k]["high"], "mm", "manufacturer excerpt", "#11", "verify submittal drawing")
    n40 = next(r["racks"] for r in sv if r["enclosure"] == "c40hc" and r["feasible"]); n20 = next(r["racks"] for r in sv if r["enclosure"] == "c20hc" and r["feasible"])
    add("ENV-RACKS-40HC", n40, 0, n40, "racks", "calculated", "#11", "side-shift lift, egress and containment reviews"); add("ENV-RACKS-20HC", n20, 0, n20, "racks", "calculated", "#11", "as 40HC; box dimensions partly assumed")
    add("ENV-PURPOSE-WIDTH", pw[0]["internal"], None, None, "mm inside", "calculated", "#11", "road permit or split module")
    add("ENV-SERVICE-FRONT", g.front_need(i), i("clr.service"), 1450, "mm", "calculated", "#11", "lift selection and local code"); add("ENV-SERVICE-REAR", i("clr.service"), 762, 1219, "mm", "assumption", "#11", "local code")
    add("ENV-RACK-MASS", i("rack.dynamic"), None, i("rack.static"), "kg loaded rack", "manufacturer excerpt", "#28", "floor capacity unknown"); add("ENV-RACK-MASS-ACCEL", i("gb200.mass"), i("gb200.mass") * 0.78, i("gb200.mass"), "kg", "manufacturer excerpt", "#28", "two listings disagree")
    for k, v in mods.items():
        T = k.upper().replace("_", "-")
        add(f"ENV-IT-PEAK-{T}", v["peak_kw"], *unc[k]["peak_kw"], "kW at rack input", "calculated", "#12", "workload from #2 and measured traces"); add(f"ENV-IT-AVG-{T}", v["avg_kw"], *unc[k]["avg_kw"], "kW at rack input", "calculated", "#12", "workload from #2")
        ok = [a["pue"] for a in e1 if a["case"] == k and not a["veto"]]
        sp = [b["site_peak_kw"] for b in R["boundaries"] if b["case"] == k]
        add(f"ENV-SITE-PEAK-{T}", max(sp), min(sp), None, "kW at utility meter, dry rejection, Phoenix base, Chicago low", "calculated", "#13", "supplier curves; excludes battery recharge")
        add(f"ENV-PUE-{T}", (min(ok) + max(ok)) / 2, min(ok), max(ok), "annual ratio, screened-in methods, constant peak load", "calculated", "#16", "supplier curves and part-load data")
    for b in R["boundaries"][1::2]: add(f"ENV-HEAT-SINK-{b['case'].upper().replace('_', '-')}", b["final_sink"], None, b["final_sink"] * (1 + (8 * (i("dgxh200.heat_w") - i("dgxh200.max_w")) / 1000 / mods["gpu_air"]["peak_kw"] if b["case"] == "gpu_air" else 0)) if b["case"] == "gpu_air" else None, "kW rejected", "calculated", "#16", "supplier curves")
    add("ENV-LIQUID-SUPPLY", i("w.d2c"), 32, 45, "C at rack", "rack vendor excerpt", "#30", "OEM coolant and temperature approval"); add("ENV-LIQUID-FLOW-ACCEL", i("gb200.flow_lpm"), 120, 130, "L/min per rack", "rack vendor excerpt", "#30", "OEM confirmation")
    add("ENV-AIR-INLET", i("sup.air"), 18, 27, "C", "secondary source", "#16", "ASHRAE primary text"); add("ENV-AC-SUPPLY", i("elec.v"), 380, 415, "V three phase", "assumption", "#13", "site jurisdiction")
    return table(["ID", "Base", "Low", "High", "Unit and boundary", "Basis", "Issue", "Hold"], [[e["id"], *[("" if e[q] is None else f(float(e[q]), 2 if "PUE" in e["id"] else 1)) for q in ("base", "low", "high")], e["unit"], e["basis"], e["issue"], e["hold"]] for e in E]), E

MARK = re.compile(r"(<!-- table:(\w+) -->\n).*?(<!-- /table -->)", re.S)

def docs():
    for d in ("hardware/mechanical", "power", "cooling", "validation", "decisions"):
        yield from sorted((REPO / d).glob("*.md"))

def refresh(T, write):
    stale, used = [], set()
    for path in docs():
        old = path.read_text(); used |= {x[1] for x in MARK.findall(old)}
        new = MARK.sub(lambda k: k[1] + T[k[2]] + "\n" + k[3], old)
        if new != old: stale.append(str(path.relative_to(REPO)))
        if new != old and write: path.write_text(new)
    return stale, used

def rounded(o):
    if isinstance(o, float): return round(o, 6) if abs(o) != float("inf") else None
    if isinstance(o, dict): return {str(k): rounded(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [rounded(v) for v in o]
    return o

def main(check=False):
    i = Inputs(); T, R, (items, cg) = compute(i); stale, used = refresh(T, not check)
    env = dict(status="candidate envelopes from desk research. Not reviewed, not qualified.", schema=1, items=R.pop("envelopes"))
    for name, body in (("results.json", R), ("envelopes.json", env)):
        txt = json.dumps(rounded(body), indent=1) + "\n"; q = OUT / name
        if not q.exists() or q.read_text() != txt:
            stale.append(f"outputs/{name}")
            if not check: q.write_text(txt)
    before = {q: q.read_text() for d in ("hardware/mechanical", "power", "cooling") for q in (REPO / d / "figures").glob("*.svg")}
    for fn in (figures.plan, figures.section, figures.oneline, figures.pump, figures.loop): fn(i)
    figures.mass(i, items, cg)
    for q in [q for d in ("hardware/mechanical", "power", "cooling") for q in (REPO / d / "figures").glob("*.svg")]:
        if before.get(q) != q.read_text(): stale.append(str(q.relative_to(REPO)))
    print("unused tables:", sorted(set(T) - used)) if set(T) - used else None
    if check and stale: print("STALE:", *stale, sep="\n  "); return 1
    print("up to date" if not stale else f"updated {len(stale)} files"); return 0

if __name__ == "__main__": sys.exit(main("--check" in sys.argv))
