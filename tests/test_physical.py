import hashlib, gzip, json, math, pathlib, re, sys, unittest
REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "calculations/physical"))
from physcalc import edge as ed, cooling as c, geometry as g, heatreuse as hr, loads as l, microgrid as m, power as p, storage as st, structure as s, tolerance as tl, transient as t
from physcalc.inputs import CLASSES, ROOT, Inputs, manifest, register, sources, weather
import run

I = Inputs()

class Register(unittest.TestCase):
    def test_every_input_is_classed_sourced_and_ordered(self):
        src = sources()
        for k, v in register().items():
            self.assertIn(v["cls"], CLASSES, k); self.assertIn(v["source"], src, k); self.assertTrue(v["unit"], k)
            self.assertLessEqual(v["low"], v["base"], k); self.assertLessEqual(v["base"], v["high"], k)
    def test_assumptions_never_claim_a_manufacturer(self):
        for k, v in register().items():
            if v["source"] == "ASM": self.assertEqual(v["cls"], "assumption", k)
    def test_unknown_override_rejected(self):
        with self.assertRaises(KeyError): Inputs({"rack.widht": 1})
    def test_weather_hashes(self):
        for k, v in manifest().items():
            body = gzip.decompress((ROOT / f"data/weather/{k}.csv.gz").read_bytes())
            self.assertEqual(hashlib.sha256(body).hexdigest(), v["csv_sha256"]); self.assertEqual(len(weather(k)), 8760)

class Geometry(unittest.TestCase):
    def test_22_racks_fail_even_in_bare_shell(self):
        self.assertTrue(all(not k["ok"] for k in g.historical_22(I)))
    def test_22_racks_fail_at_every_favourable_bound(self):
        j = I.at(low=[k for k in register() if k.startswith("clr.") or k in ("rack.w", "rack.d")], high=["c40hc.wid", "c40hc.len"])
        self.assertFalse(g.two_rows_long(j, "c40hc")["feasible"])
    def test_transverse_is_only_container_layout_left(self):
        ok = {(r["enclosure"], r["layout"]): r["racks"] for r in g.survey(I) if r["feasible"]}
        self.assertEqual(ok, {("c20hc", "transverse rows of 2"): 2, ("c40hc", "transverse rows of 2"): 8})
    def test_transverse_length_independently_summed(self):
        # rear, [rack, front, rack, rear] x 2 for four rows
        used = I("clr.service") + 2 * (2 * I("rack.d") + g.front_need(I) + I("clr.service"))
        self.assertLessEqual(used, 12032 - 120 - 1500); self.assertGreater(used + I("rack.d") + g.front_need(I), 12032 - 120 - 1500)
    def test_reserve_reduces_or_holds_count(self):
        for u in g.UNITS:
            f = g.rack_fill(I, u); self.assertLessEqual(f["reserve"]["units"], f["no_reserve"]["units"])
        self.assertEqual(g.rack_fill(I, "dgxh200")["reserve"]["units"], 4)
    def test_extraction_turning_fails_and_shift_passes(self):
        self.assertTrue(g.extraction(I, "dgxb200", 1032, "c40hc", turning=False)["complete"])
        self.assertFalse(g.extraction(I, "dgxb200", 1032, "c40hc")["complete"])
    def test_purpose_width_formula(self):
        w = g.purpose_width(I, 1)["internal"]; self.assertAlmostEqual(w, 120 + 1115 + 914 + 1274.7)
        self.assertIn("over", g.road_class(g.purpose_width(I, 1)["external"]))
    def test_rack_scale_height_conflict(self): self.assertFalse(g.rack_scale(I, "c40hc")[0]["ok"])

class Structure(unittest.TestCase):
    M = [450.0, 450.0, 450.0, 450.0, 500.0]
    def test_reactions_and_moments_reconcile(self):
        for cool in (0, 300):
            it = s.ledger(I, self.M, coolant_l=cool); cg, r = s.cog(it), s.corner_reactions(I, it)
            W = cg["mass_kg"] * s.G / 1000
            self.assertAlmostEqual(sum(r.values()), W, 9)
            self.assertAlmostEqual((r["x1y0"] + r["x1y1"]) * 12.032, W * cg["x"], 9); self.assertAlmostEqual((r["x0y1"] + r["x1y1"]) * 2.352, W * cg["y"], 9)
    def test_wet_minus_dry_is_coolant(self):
        a, b = (sum(k[1] for k in s.ledger(I, self.M, coolant_l=w)) for w in (0, 200)); self.assertAlmostEqual(b - a, 200 * 1.015)
    def test_same_configuration_as_c1(self):
        self.assertEqual(len(g.transverse_x(I, "c40hc")) * 2, g.transverse(I, "c40hc")["racks"]); self.assertLessEqual(g.transverse_x(I, "c40hc")[-1] + I("rack.d") / 2 + I("clr.service"), 12032 - 60)
        with self.assertRaises(ValueError): s.ledger(I, [500] * 9)
    def test_overweight_detected(self): self.assertFalse(s.payload_check(I, s.ledger(I, [4000] * 8))["ok"])

class Tolerance(unittest.TestCase):
    def test_worst_case_not_better_than_rss(self):
        for n in tl.STACKS:
            x = tl.stack(n); self.assertLessEqual(x["worst_case"], x["rss"]); self.assertTrue(x["ok_worst"])
    def test_mismatched_port_rejected(self):
        a = dict(service="coolant supply", size="DN25", gender="male", medium="PG25", pressure_class="TBD-A", key_code="S1"); b = a | dict(gender="female")
        self.assertTrue(tl.mate(a, b)["accept"])
        self.assertFalse(tl.mate(a, b | dict(key_code="R1", service="coolant return"))["accept"]); self.assertFalse(tl.mate(a, a)["accept"]); self.assertFalse(tl.mate(a, b | dict(medium=None))["accept"])
    def test_obstructed_exit_rejected(self):
        self.assertTrue(tl.egress(1032, 762)["accept"]); self.assertFalse(tl.egress(1032, 762, [300])["accept"])

class Loads(unittest.TestCase):
    def test_b200_power_matches_published_btu(self): self.assertAlmostEqual(l.btuh(14.3), 48794, delta=1)
    def test_airflow_rise_agrees_between_products(self):
        self.assertAlmostEqual(l.air_rise(I, 14.3, 1550), l.air_rise(I, 10.2, 1105), delta=0.2)
    def test_kw_kva_kwh_are_distinct(self):
        v = l.module(I, "cpu"); self.assertGreater(v["peak_kva"], v["peak_kw"]); self.assertAlmostEqual(v["annual_kwh"], v["avg_kw"] * 8760)
    def test_accelerators_get_no_diversity(self):
        a, b = l.module(I, "gpu_air"), l.module(Inputs({"load.diversity": 0.5}), "gpu_air"); self.assertGreaterEqual(b["peak_kw"], a["accel_kw"]); self.assertEqual(a["accel_kw"], 81.6)
    def test_redundant_psu_is_not_load(self): self.assertAlmostEqual(l.psu_double_count(I)["overstatement"], 19.8 / 10.2)
    def test_historic_arithmetic(self):
        self.assertEqual(l.historic()["total_u"], 924); self.assertEqual(l.historic(reserve_u=4)["total_u"], 836); self.assertAlmostEqual(l.historic(w_per_u=150)["kw"], 138.6); self.assertAlmostEqual(6 * l.historic(w_per_u=150)["kw"], 831.6)
    def test_schedules_respect_space_mass_and_rack_count(self):
        for k, v in l.CASES.items():
            for r in [v["schedule"], *v["extra"]]:
                if r != "gb200": self.assertLessEqual(l.rack_u(I, r), 38); self.assertLessEqual(l.rack_mass(I, r), I("rack.dynamic"))
            if v["enclosure"] == "c40hc": self.assertLessEqual(v["racks"] + len(v["extra"]), g.transverse(I, "c40hc")["racks"])
    def test_base_inside_range(self):
        for k in l.CASES:
            lo, hi = l.uncertainty(I, k)["peak_kw"]; self.assertLessEqual(lo, l.module(I, k)["peak_kw"]); self.assertGreaterEqual(hi, l.module(I, k)["peak_kw"])

class Power(unittest.TestCase):
    def test_energy_closes(self):
        for a in p.TOPOLOGIES:
            b = p.budget(I, a, 100, 25); self.assertAlmostEqual(b["utility_kw"], 125 + b["losses_kw"])
    def test_single_feed_loss_drops_single_path(self):
        A, B, C, D = (p.budget(I, a, 100, state="one_feed_loss")["served"] for a in p.TOPOLOGIES); self.assertEqual((A, B, C, D), (False, False, True, True))
    def test_dual_path_sized_for_whole_load(self):
        n, x = (p.budget(I, list(p.TOPOLOGIES)[2], 100, state=z) for z in ("normal", "one_feed_loss"))
        self.assertAlmostEqual(n["path_kw"] * 2, x["path_kw"]); self.assertAlmostEqual(n["required_ampacity"], x["required_ampacity"])
    def test_maintenance_exposes_n_ups(self): self.assertFalse(p.budget(I, list(p.TOPOLOGIES)[0], 100, state="maintenance")["ups_protected"])
    def test_missing_utility_input_blocks_rating(self):
        self.assertFalse(p.final_rating_allowed(p.MISSING_UTILITY[1:])["allowed"]); self.assertTrue(p.final_rating_allowed(p.MISSING_UTILITY)["allowed"])
    def test_study_matrix_complete_and_owned(self):
        r = p.study_matrix(); self.assertEqual(len(r), 36); self.assertTrue(all(o for x in r for _, o in x["missing"])); self.assertEqual({x["status"] for x in r}, {"blocked"})
    def test_protection_gap_and_unknown_block_release(self):
        self.assertFalse(p.clears_by_overcurrent(2, 5)["release"]); self.assertFalse(p.clears_by_overcurrent(None, 5)["release"]); self.assertTrue(p.clears_by_overcurrent(10, 5)["release"])
    def test_every_meter_and_boundary_owned(self): self.assertTrue(all(x[2] for x in p.METERS + p.PROTECTION))

class Storage(unittest.TestCase):
    def test_power_limit_is_not_energy_limit(self):
        a = st.autonomy(I, 180, 1, 1); self.assertFalse(a["power_ok"]); self.assertEqual(a["bound"], "power"); self.assertGreater(st.usable_kwh(I, 1), 3)
    def test_end_of_life_shorter(self):
        self.assertAlmostEqual(st.autonomy(I, 100, 5, 1, True)["runtime_min"], 0.8 * st.autonomy(I, 100, 5, 1)["runtime_min"])
    def test_spare_string_meets_window(self):
        for w in (5, 15): self.assertTrue(st.autonomy(I, 150, w, st.cabinets_for(I, 150, w) - 1, True)["meets"])
    def test_sequences(self):
        n = st.cabinets_for(I, 100, 15); r = {k: st.outage(I, 100, n, **v) for k, v in st.SCENARIOS.items()}
        self.assertTrue(r["normal start"]["survived"]); self.assertFalse(r["generator fails to start"]["survived"]); self.assertTrue(all(x["orderly"] for x in r.values()))
    def test_no_spare_can_drop_load(self): self.assertFalse(st.outage(I, 190, 1)["orderly"])

class Cooling(unittest.TestCase):
    def test_wet_bulb_reference(self):
        self.assertAlmostEqual(c.wet_bulb(30, 50, 101325), 22.0, delta=0.3); self.assertAlmostEqual(c.wet_bulb(20, 100, 101325), 20, delta=0.05)
    def test_dew_point_reference(self): self.assertAlmostEqual(c.dew_point(25, 50), 13.9, delta=0.2)
    def test_heat_split_closes(self):
        for me in c.METHODS: x = c.split(I, me, 100); self.assertAlmostEqual(sum(x.values()), 100)
    def test_liquid_capture_limited_to_capable_heat(self): self.assertAlmostEqual(c.split(I, "direct-to-chip", 150, 132)["liquid_kw"], 132 * 0.87)
    def test_boundary_ledger_closes(self):
        b = c.boundaries(I, "direct-to-chip", 100, 2, 5); self.assertAlmostEqual(b["final_sink"], b["to_liquid"] + b["to_room_air"] + b["room_fans"] + b["pumps"] + b["ups_and_distribution"] + b["compressor"])
    def test_water_and_pue_bounds(self):
        wx = weather("phoenix"); d, e = (c.annual(I, "contained air", 100, wx, x) for x in (False, True))
        self.assertEqual(d["withdrawal_l"], 0); self.assertGreater(d["pue"], e["pue"]); self.assertGreater(e["pue"], 1); self.assertAlmostEqual(e["withdrawal_l"], e["consumption_l"] + e["discharge_l"])
    def test_density_vetoes(self):
        self.assertTrue(c.vetoes(I, "contained air", "gpu_liquid", 132)[0]); self.assertFalse(c.vetoes(I, "contained air", "gpu_air", 20.4)[0])
    def test_flow_round_trip(self):
        for d in (8, 12): self.assertAlmostEqual(c.flow_lpm(I, 115, d) / 60000 * 1015 * 3900 * d / 1000, 115)
    def test_vendor_flow_consistent(self): self.assertAlmostEqual(115e3 / (130 / 60000 * 1015 * 3900), 13.4, delta=0.1)
    def test_pump_region(self): self.assertEqual([c.in_region(x) for x in c.pump_points([345], I, (8, 12))], [False, True])
    def test_slow_leak_overflows(self): self.assertFalse(c.leak(I, 115, 115, 10, 180, 60, 20, 17)["tray_ok"])

class Transient(unittest.TestCase):
    def test_hand_calculation(self):
        cap = 50 * 1.17 * 1006 / 1000 + 2000 * 600 * 0.3 / 1000; self.assertAlmostEqual(t.time_to_limit(I, 90, 50, 2000, 24, 30), cap * 6 / 90)
    def test_unknown_margin_fails(self):
        self.assertTrue(t.review(None, 60).startswith("fail")); self.assertTrue(t.review(30, None).startswith("fail")); self.assertTrue(t.review(30, 60).startswith("fail")); self.assertEqual(t.review(90, 60), "pass")
    def test_recirculation_heats_inlet(self): self.assertGreater(t.hot_inlet(I, 24, 0.5)["inlet"], 30)
    def test_two_node_matches_session4_and_bounds(self):
        v = ed.cooling_loss(I, 35.7); a = (I, 35.7, v["volume_m3"], ed.mass(I)["it"], 24, 30)
        for ua, s in ((1, 5.0), (3, 6.2), (10, 16.2), (30, 23.9)): self.assertAlmostEqual(t.two_node_time(*a, ua), s, delta=0.1)
        self.assertLess(v["air_only_s"], v["airflow_s"]); self.assertLess(v["airflow_s"], v["mixed_s"]); self.assertAlmostEqual(t.two_node_time(*a, 1e6), v["mixed_s"], 2)
    def test_recirculation_limit_is_consistent(self):
        r = t.max_recirc(I, 24, 30); self.assertAlmostEqual(t.hot_inlet(I, 24, r)["inlet"], 30)
    def test_altitude(self): self.assertEqual(t.altitude_limit(35, 1500), 33); self.assertEqual(t.altitude_limit(35, 100), 35)
    def test_four_failures_fully_defined(self): self.assertEqual(len(t.FAILURES), 4); self.assertTrue(all(all(x.values()) for x in t.FAILURES))

class Microgrid(unittest.TestCase):
    @classmethod
    def setUpClass(k):
        man = manifest()["phoenix"]; k.pv = m.pv_series(I, weather("phoenix"), man["lat"], man["lon"], man["tz"]); k.load = [90.0] * 8760; k.o = m.worst_window(k.pv)
    def test_annual_balance_closes(self):
        for kw in ({}, dict(bess_kwh=1000, bess_kw=250), dict(bess_kwh=1000, bess_kw=250, island=True, gen_kw=50, fuel_h=10)):
            self.assertAlmostEqual(m.simulate(I, self.load, self.pv, outage=self.o, **kw)["residual"], 0, 5)
    def test_pv_yield_plausible(self): self.assertTrue(1500 < sum(self.pv) / 500 < 2000)
    def test_solar_resource_matches_satellite_record(self):
        for s in ("chicago", "phoenix"): self.assertAlmostEqual(sum(h["ghi"] for h in weather(s)) / 1000 / I(f"chk.ghi_{s}"), 1, delta=0.05)
    def test_no_island_means_critical_load_unserved(self):
        r = m.simulate(I, self.load, self.pv, bess_kwh=1000, bess_kw=250, outage=self.o); self.assertAlmostEqual(r["unmet_crit"], 72 * 90 * 0.6)
    def test_fuel_limit(self):
        r = m.simulate(I, self.load, [0.0] * 8760, gen_kw=400, fuel_h=24, outage=self.o); self.assertAlmostEqual(r["unmet_crit"], 48 * 54)
    def test_unapproved_modes_denied(self):
        self.assertFalse(m.permission(request=["island"])["allowed"]); self.assertFalse(m.permission(island_approved=True, request=["island", "export"])["allowed"])

class Edge(unittest.TestCase):
    def test_600_fits_800_blocks_egress(self):
        self.assertTrue(all(k["ok"] for k in ed.space(I)["checks"])); bad = [k["check"] for k in ed.space(I, 800)["checks"] if not k["ok"]]; self.assertIn("side passage for egress", bad)
    def test_bounds_are_ordered(self):
        x = ed.cooling_loss(I, 35.7); self.assertLess(x["air_only_s"], x["mixed_s"]); self.assertLess(x["pass_s"], x["mixed_s"]); self.assertAlmostEqual(x["mixed_s"], x["capacity_kj_k"] * 6 / 35.7)
    def test_additions(self):
        a = ed.additions(I); self.assertGreater(a["left_m3"], 0); self.assertAlmostEqual(a["kwh"], a["load_kw"] / 20)
    def test_cooling_supply(self):
        self.assertAlmostEqual(ed.cooling_supply(I)["total"], 35.7 / (1.17 * 1.006 * 11.4) * 0.5 / 0.5 + 35.7 * 0.015, 3); self.assertEqual([r["seconds"] for r in ed.ride_cases(I)][:2], [20, 80])
    def test_three_nodes(self): self.assertEqual(sum(r["dgxh200"] for r in ed.RACKS), 3); self.assertAlmostEqual(ed.mass(I)["parts"]["racks"], 2 * (I("rack.mass") + I("rack.acc_mass")) + 3 * I("dgxh200.mass"))

class Reuse(unittest.TestCase):
    def test_monthly_use_bounded_by_source_and_demand(self):
        for need in (35, 55):
            for x in hr.hourly_reuse(weather("chicago"), 86, 3.0, 18, 5, 45, need)["months"]:
                self.assertLessEqual(x["used"], x["demand"] + 1e-6); self.assertLessEqual(x["used"] - x["hp_kwh"], x["source"]); self.assertAlmostEqual(x["used"] - x["hp_kwh"] + x["rejected"], x["source"])
    def test_zero_offtake_rejects_everything(self):
        for x in hr.hourly_reuse(weather("chicago"), 86, 0, 18, 0, 45, 35)["months"]: self.assertAlmostEqual(x["rejected"], x["source"])
    def test_price_threshold(self): self.assertAlmostEqual(hr.price_threshold(1000, 200, 0.1, 80), 0.1); self.assertEqual(hr.price_threshold(0, 0, 1, 1), float("inf"))

class Ledgers(unittest.TestCase):
    def records(self, kind): return [r for e in "CDE" for r in json.loads((REPO / f"requirements/ledger/{e}.json").read_text())["records"] if r["type"] == kind]
    def test_requirements_are_measurable_unique_and_unreviewed(self):
        reqs, vers = self.records("requirement"), self.records("verification"); ids = [r["id"] for r in reqs + vers]; self.assertEqual(len(ids), len(set(ids)))
        for r in reqs:
            self.assertIn(" shall ", r["statement"]); self.assertEqual(r["status"], "draft"); self.assertIsNotNone(r["acceptance"]["threshold"])
            self.assertTrue((REPO / re.search(r"Evidence: (\S+)\.$", r["rationale"])[1]).exists())
            if r["safety"]: self.assertTrue(r["hazards"] and r["components"])
        self.assertEqual({f"{r['id']}@1" for r in reqs}, {x for v in vers for x in v["verifies"]})
        self.assertTrue(all(v["result"] == "planned" and v["evidence_kind"] == "none" for v in vers)); self.assertFalse(self.records("review"))
    def test_thresholds_match_calculations(self):
        q = {r["id"]: r["acceptance"]["threshold"] for r in self.records("requirement")}
        self.assertAlmostEqual(q["REQ-C1-001"], g.front_need(I), delta=1); self.assertAlmostEqual(q["REQ-D1-001"], l.module(I, "gpu_air")["peak_kw"], delta=0.1)
        v = l.module(I, "gpu_liquid"); self.assertAlmostEqual(q["REQ-E1-001"], c.split(I, "direct-to-chip", v["heat_kw"], 132)["air_kw"], delta=0.1); self.assertAlmostEqual(q["REQ-E2-001"], c.flow_lpm(I, 115, 12), delta=0.1)

class Published(unittest.TestCase):
    def test_committed_outputs_and_documents_are_current(self): self.assertEqual(run.main(check=True), 0)

if __name__ == "__main__": unittest.main()
