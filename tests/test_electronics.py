"""CP-F1, F2, F4 and F5 acceptance checks. Standard library only."""
import copy
import json
import math
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1] / "electronics"
sys.path.insert(0, str(HERE))
from elec import trip  # noqa: E402
from elec import control as c, production as p, signals as s, sourcing as src  # noqa: E402


class Sourcing(unittest.TestCase):
    items = json.loads((HERE / "data/modules.json").read_text())["items"]

    def test_catalogue_is_complete(self):
        for i in self.items:
            with self.subTest(i["name"]):
                self.assertEqual(src.check(i), [])
        self.assertEqual(len({i["id"] for i in self.items}), len(self.items))

    def test_custom_protection_and_vague_reasons_rejected(self):
        bms = next(i for i in self.items if i["id"] == "F1-04")
        for route in ("outsourced_custom", "internal"):
            self.assertEqual(src.check({**bms, "route": route}), ["CUSTOM_PROTECTION_REJECTED", "NO_MEASURABLE_JUSTIFICATION"])
        self.assertIn("MISSING_FAILURE_MODE", src.check({**bms, "failure_mode": ""}))

    def test_break_even(self):
        self.assertEqual(src.break_even(120000, 400, 150, 30000, 5), 1080)
        self.assertIsNone(src.break_even(120000, 150, 150, 0, 5))


class Signals(unittest.TestCase):
    CH = {"unit": "Cel", "lo": 0, "hi": 50, "stale_ms": 1500, "max_disagreement": 1.0,
          "calibration": {"range": [0, 50], "points": [[4, 0], [12, 25], [20, 50]], "tolerance": 0.1}}
    OK = {"t_ms": 1000, "ma": 12.0}

    def test_good(self):
        self.assertEqual(s.assess(self.CH, self.OK, 1200, peer=25.3), {"value": 25.0, "unit": "Cel", "quality": "good", "reason": None})

    def test_required_faults_are_bad_and_carry_no_value_or_command(self):
        cases = {"scale_not_as_calibrated": ({**self.CH, "lo": 50, "hi": 0}, self.OK, 1200), "open_circuit": (self.CH, {"t_ms": 1000, "ma": 0.0}, 1200),
                 "no_response": (self.CH, None, 1200), "stale": (self.CH, self.OK, 2501), "short_circuit": (self.CH, {"t_ms": 1000, "ma": 21.5}, 1200),
                 "transport_error": (self.CH, {**self.OK, "crc_ok": False}, 1200), "time_in_future": (self.CH, self.OK, 900), "not_a_number": (self.CH, {"t_ms": 1000, "ma": math.nan}, 1200)}
        for why, args in cases.items():
            with self.subTest(why):
                r = s.assess(*args)
                self.assertEqual((r["quality"], r["reason"], r["value"]), ("bad", why, None))
                self.assertEqual(set(r), {"value", "unit", "quality", "reason"})

    def test_uncalibrated_channel_is_bad(self):
        self.assertEqual(s.assess({**self.CH, "calibration": None}, self.OK, 1200)["quality"], "bad")

    def test_disagreement_is_uncertain(self):
        self.assertEqual(s.assess(self.CH, self.OK, 1200, peer=27)["reason"], "disagrees_with_peer")

    def test_budget_numbers_used_in_f2(self):
        k = s.chains()
        self.assertAlmostEqual(k["supply_temperature_K"]["rss"], 0.250, 3)
        self.assertAlmostEqual(k["loop_heat_relative"]["unmatched_rss_at_5K"], 0.0709, 4)
        self.assertAlmostEqual(k["loop_heat_relative"]["matched_rss"], 0.0091, 4)
        self.assertAlmostEqual(s.rtu_cycle_ms(8, 10, 19200, 20), 343.33, 2)

    def test_wider_span_and_glycol_figures(self):
        k = s.combine({"rtd": s.rtd_class_a(52), "tx": 0.1, "card": 0.002 * 80, "adc": s.quantisation(80, 12), "ambient": 0.05})
        self.assertAlmostEqual(k["rss"], 0.320, 3)
        self.assertAlmostEqual(k["worst"], 0.574, 3)
        self.assertAlmostEqual(s.WATER_RHO * s.WATER_CP / (1015 * 3900) - 1, 0.053, 3)

    def test_heat_error_against_direct_perturbation(self):
        """First-order formula against a brute-force corner search."""
        q0 = s.heat(60, 10)
        worst = max(abs(s.heat(60 * (1 + a * 0.005), 10 + b * 0.2) / q0 - 1) for a in (-1, 1) for b in (-1, 1))
        self.assertAlmostEqual(worst, 0.005 + 0.02, 3)


class Production(unittest.TestCase):
    def setUp(self):
        d = json.loads((HERE / "data/board_traveller.json").read_text())
        self.b, self.f, self.l, self.r = d["board"], d["fixtures"], d["limits"], d["registry"]

    def run_(self):
        return p.release_blocks(self.b, self.f, self.l, self.r)

    def test_board_is_blocked_until_rework_is_retested(self):
        full = self.b["records"]
        self.b["records"] = full[:3]
        self.assertEqual(self.run_(), ["OUT_OF_LIMITS_rtd_simulated_25C"])
        self.b["records"] = full[:4]
        self.assertIn("NOT_REPEATED_AFTER_REWORK_FUNCTIONAL", self.run_())
        self.b["records"] = full
        self.assertEqual(self.run_(), [])

    def test_blocking_cases(self):
        last = self.b["records"][-1]
        cases = {"OUT_OF_LIMITS_rtd_simulated_25C": lambda: last["measurements"]["rtd_simulated_25C"].update(value=25.17),  # inside tolerance, outside the guard band
                 "FIXTURE_CALIBRATION_EXPIRED": lambda: last.update(fixture="FX-2"), "DUPLICATE_SERIAL": lambda: self.r.update({"PB-0001": "fp-other"}),
                 "DUPLICATE_KEY": lambda: self.r.update({"PB-0009": "fp-0001"}), "FIXTURE_NOT_PROVEN": lambda: self.f["FX-1"]["golden_checks"][0].update(bad_board_failed=False),
                 "FIRMWARE_NOT_RELEASED": lambda: self.b["records"][4].update(release="cp:rel:agg-fw/debug"), "DEBUG_PORT_OPEN": lambda: self.b["records"][4].update(debug_port_locked=False),
                 "MEASUREMENT_INVALID_rail_3v3": lambda: last["measurements"]["rail_3v3"].update(unit="mV"), "REWORK_NOT_AUTHORISED": lambda: self.b["records"][3].pop("authorised_by")}
        for why, change in cases.items():
            with self.subTest(why):
                self.setUp(); last = self.b["records"][-1]
                change()
                self.assertEqual(self.run_(), [why])

    def test_fixture_that_cannot_decide(self):
        with self.assertRaises(ValueError):
            p.accept_limits(24.8, 25.2, 0.2)


class Control(unittest.TestCase):
    tab = c.load()

    def drive(self, *steps):
        st = c.initial(self.tab)
        for ev, who in steps:
            st, rec = c.step(self.tab, st, ev, who)
        return st, rec
    RUN = [("power_on", "field_device"), ("self_test_pass", "plc"), ("sensors_good", "plc"), ("start_authorised", "local_operator")]

    def test_every_reachable_state_obeys_the_rules(self):
        self.assertEqual(c.violations(self.tab), [])

    def test_required_cases(self):
        self.assertEqual(self.drive(*self.RUN)[0]["state"], "RUN_AUTO")
        self.assertEqual(self.drive(*self.RUN, ("sensors_bad", "plc"))[0]["state"], "FALLBACK")
        self.assertEqual(self.drive(*self.RUN, ("sensors_bad", "plc"), ("sensors_good", "plc"))[0]["state"], "FALLBACK")
        self.assertEqual(self.drive(*self.RUN, ("watchdog_expired", "field_device"))[0]["state"], "TRIPPED")
        self.assertEqual(self.drive(*self.RUN, ("supervisor_lost", "plc"))[0]["state"], "RUN_AUTO")
        restart = [("power_lost", "field_device"), ("power_on", "field_device"), ("self_test_pass", "plc")]
        self.assertEqual(self.drive(*self.RUN, *restart)[0]["state"], "READY")  # no automatic restart
        self.assertEqual(self.drive(*self.RUN, ("trip_asserted", "protection_device"), *restart)[0]["state"], "TRIPPED")  # latch survives power loss

    def test_latch(self):
        t = [*self.RUN, ("trip_asserted", "protection_device")]
        for who in ("cloud", "ai_agent", "digital_twin", "plc"):
            st, rec = self.drive(*t, ("trip_condition_gone", "protection_device"), ("latch_reset", who))
            self.assertEqual((st["latch"], rec["result"]), (True, "rejected"))
        self.assertTrue(self.drive(*t, ("latch_reset", "local_operator"))[0]["latch"])  # condition still present
        self.assertEqual(self.drive(*t, ("trip_condition_gone", "protection_device"), ("latch_reset", "local_operator"))[0]["state"], "READY")

    def test_approved_request(self):
        plant, _ = self.drive(*self.RUN)
        lim = {"supply_temperature": {"unit": "Cel", "lo": 20, "hi": 30, "current": 25, "max_step": 1}}
        good = {"actor": "site_broker", "origin": "person", "person_on_site": True, "proposed_by": "agent-1", "approved_by": "person-1", "epoch": 4, "sequence": 8, "issued_s": 100, "expires_s": 160, "setpoint": "supply_temperature", "value": 25.5, "unit": "Cel"}
        judge = lambda p=plant, now=120, on=True, **k: c.judge_request(p, {**good, **k}, now, lim, 7, 4, on)
        self.assertEqual(judge(), (True, "accepted"))
        self.assertEqual(c.judge_request(plant, good, 120, lim, 7, 4), (False, "interface_disabled"))  # the default
        for k, why in [({"on": False}, "interface_disabled"), ({"origin": "service"}, "origin_not_a_named_person"), ({"origin": None}, "origin_not_a_named_person"), ({"person_on_site": False}, "person_not_on_site"), ({"person_on_site": None}, "person_not_on_site"),
                       ({"actor": "ai_agent"}, "actor_not_authorised"), ({"approved_by": "agent-1"}, "no_independent_approval"), ({"approved_by": None}, "no_independent_approval"),
                       ({"sequence": 7}, "replayed"), ({"epoch": 3}, "approved_for_earlier_state"), ({"epoch": None}, "approved_for_earlier_state"), ({"now": 160}, "expired_or_future"), ({"now": 99}, "expired_or_future"), ({"setpoint": "trip_limit"}, "setpoint_not_writable"),
                       ({"unit": "[degF]"}, "wrong_unit"), ({"value": 31}, "outside_limits"), ({"value": 27}, "step_too_large"), ({"value": float("nan")}, "outside_limits"),
                       ({"p": {**plant, "manual": True}}, "manual_override_active"), ({"p": {**plant, "sensors": "bad"}}, "state_does_not_allow"), ({"p": {**plant, "state": "TRIPPED", "latch": True}}, "state_does_not_allow")]:
            with self.subTest(why, k=k):
                self.assertEqual(judge(**k), (False, why))

    def test_approval_does_not_survive_a_trip_or_restart(self):
        st, epoch = c.initial(self.tab), 0
        back = [("trip_asserted", "protection_device"), ("trip_condition_gone", "protection_device"), ("latch_reset", "local_operator"), ("start_authorised", "local_operator")]
        seen = {}
        for ev, who in [*self.RUN, *back, ("supervisor_lost", "plc")]:
            st, rec = c.step(self.tab, st, ev, who)
            new = c.next_epoch(epoch, rec)
            seen[ev], epoch = new - epoch, new
        self.assertEqual(st["state"], "RUN_AUTO")
        self.assertEqual((seen["trip_asserted"], seen["latch_reset"], seen["supervisor_lost"]), (1, 1, 0))
        self.assertEqual(epoch, 6)

    def test_trip_removes_heat_and_leaves_cooling(self):
        o = self.tab["outputs"]
        for s in ("TRIPPED", "OFF", "SELF_TEST", "READY"):
            self.assertEqual((o["it_heat_permissive"][s], o["cooling"][s], o["gas_ventilation"][s]), (False, "hold", "hold"))
        for name, value, code in [("cooling", "off", "COOLING_OR_VENTILATION_SWITCHED_OFF"), ("it_heat_permissive", True, "IT_HEAT_ALLOWED_WHEN_STOPPED")]:
            bad = json.loads(json.dumps(self.tab)); bad["outputs"][name]["TRIPPED"] = value
            self.assertIn(code, {v[0] for v in c.violations(bad)})

    def test_cooling_returns_alone_only_when_every_condition_is_known_good(self):
        good = dict(c.COOLING_RETURN)
        self.assertEqual(c.cooling_waits_for(good), [])
        for k, v in good.items():
            self.assertEqual(c.cooling_waits_for({**good, k: not v}), [k])
            self.assertEqual(c.cooling_waits_for({**good, k: None}), [k])
        st, _ = self.drive(*self.RUN, ("power_lost", "field_device"), ("power_on", "field_device"), ("self_test_pass", "plc"))
        self.assertFalse(self.tab["outputs"]["it_heat_permissive"][st["state"]])

    def test_trip_timing_figures_in_f5(self):
        lo, hi = trip.chain(trip.FLOW_SWITCH, trip.LOGIC, trip.CONTACTOR)
        self.assertEqual((round(lo, 1), round(hi, 1)), (1.1, 10.1))
        self.assertAlmostEqual(trip.lagging_rise(6 / 4.588, trip.PROBE_TAU, 4.588), 1.4, 1)
        self.assertAlmostEqual(trip.lagging_rise(1, 1e-6, 5), 5, 3)  # an instant probe shows the truth

    def test_checker_catches_seeded_faults(self):
        def seeded(change):
            t = copy.deepcopy(self.tab); change(t); return {v[0] for v in c.violations(t)}
        tr = lambda t, i: next(x for x in t["transitions"] if x["id"] == i)
        self.assertIn("LATCH_CLEARED_WITHOUT_LOCAL_AUTHORITY", seeded(lambda t: t["events"]["latch_reset"]["actors"].append("ai_agent")))
        self.assertIn("LATCH_CLEARED_WITHOUT_LOCAL_AUTHORITY", seeded(lambda t: tr(t, "T13").pop("when")))
        self.assertIn("REMOTE_ACTOR_CHANGED_STATE", seeded(lambda t: t["events"]["start_authorised"]["actors"].append("cloud")))
        self.assertIn("ENERGISED_WHILE_TRIPPED", seeded(lambda t: tr(t, "T12")["from"].remove("RUN_MANUAL")))
        self.assertIn("AUTO_ON_BAD_SENSORS", seeded(lambda t: tr(t, "T06")["from"].remove("RUN_AUTO")))
        self.assertIn("STARTED_WITHOUT_AUTHORISATION", seeded(lambda t: tr(t, "T02").update(to="RUN_AUTO")))

    def test_every_transition_is_owned(self):
        for tr in self.tab["transitions"]:
            self.assertTrue(tr["owner"] and tr["evidence_needed"] and tr["verification"], tr["id"])


if __name__ == "__main__":
    unittest.main()
