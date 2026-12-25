"""CP-H2, CP-H3 and CP-H4 acceptance checks. Standard library only."""
import copy
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1] / "digital-twin"
sys.path.insert(0, str(HERE))
from sim import coupled as m  # noqa: E402
from twin import api, graph as g, interchange as ix, reconcile as rc, render  # noqa: E402

REC = g.load(HERE / "fixtures/site01.json")["records"]
OBS = json.loads((HERE / "fixtures/telemetry.json").read_text())["observations"]
TT = "cp:pos:s01.c01.cool.tt101"


class Interchange(unittest.TestCase):
    MAN = {"revision_id": "cp:rev:X/A", "length_unit": "mm", "sha256": "0", "rights": {"redistribution_review": "approved", "reviewer": "r"},
           "features": {"bbox_mm": [200, 120, 3], "volume_mm3": 1000, "holes": [[45, 25, 3.2], [52, 95, 3.2]]}}
    GOOD = {"length_unit": "mm", "revision_id": "cp:rev:X/A", "sha256": "0", "bbox_mm": [200, 120, 3], "volume_mm3": 1000, "holes": [[45, 25, 3.2], [52, 95, 3.2]]}

    def test_rules(self):
        self.assertEqual(ix.check(self.MAN, self.GOOD), [])
        for change, code in [({"length_unit": None}, "UNIT_LOST"), ({"sha256": "1"}, "HASH_MISMATCH"), ({"revision_id": "cp:rev:X/B"}, "REVISION_CHANGED"),
                             ({"bbox_mm": [5080, 3048, 76.2]}, "SILENT_SCALING"), ({"bbox_mm": [200, 121, 3]}, "ENVELOPE_CHANGED"),
                             ({"holes": [[155, 25, 3.2], [148, 95, 3.2]]}, "ORIENTATION_CHANGED"), ({"holes": [[45, 25.02, 3.2], [52, 95, 3.2]]}, "HOLE_MISALIGNED")]:
            self.assertIn(code, ix.check(self.MAN, {**self.GOOD, **change}))
        self.assertIn("REDISTRIBUTION_NOT_REVIEWED", ix.check({**self.MAN, "rights": {}}, self.GOOD))

    def test_recorded_benchmark(self):
        r = json.loads((HERE / "bench/results/interchange.json").read_text())
        self.assertTrue(all(c["as_expected"] for c in r["cases"]))
        self.assertGreater(r["board_to_panel_mm"]["raw STEP frame, no conversion"], 1)


class Coupled(unittest.TestCase):
    def test_all_thresholds(self):
        for r in m.run():
            self.assertEqual((r["evidence_class"], r["correlation"]), ("simulated", "uncorrelated"))
            for name, c in r["checks"].items():
                with self.subTest(r["scenario"], check=name):
                    self.assertTrue(c["pass"], c)

    def test_recorded_results_match_scenarios(self):
        self.assertEqual([r["scenario_sha256"] for r in json.loads((HERE / "sim/results.json").read_text())], [r["scenario_sha256"] for r in m.run()])

    def test_lagged_exchange_is_detected(self):
        x = m.values(m.read("s2_loss_of_rejection"))
        self.assertGreater(m.s2(x, 600, 60, False)["exchange_residual_relative"], 1e-4)

    def test_room_air_lies_between_its_limiting_cases(self):
        x = m.values(m.read("s3_room_air")); r = m.s3_times(x)
        self.assertAlmostEqual(r["air_only_s"], 4.59, 2)
        self.assertAlmostEqual(r["perfect_contact_s"], 27.73, 2)
        self.assertAlmostEqual(m.s3_times({**x, "air_mass_conductance": 3.1})["time_to_limit_s"], 6.3, 1)  # airflow limit
        for h, near in ((1e-6, r["air_only_s"]), (1e6, r["perfect_contact_s"])):
            self.assertAlmostEqual(m.s3_times({**x, "air_mass_conductance": h})["time_to_limit_s"], near, 2)
        self.assertGreater(m.s3(x, 24, 1, False)["exchange_residual_relative"], 1e-3)

    def test_wrong_unit_and_infeasible_load_stop(self):
        sc = m.read("s1_feeder_loop"); sc["inputs"]["it_power_ref"]["unit"] = "W"
        with self.assertRaises(ValueError):
            m.values(sc)
        with self.assertRaises(ValueError):
            m.feeder(230, 0.05, 300e3)


class Reconcile(unittest.TestCase):
    def state(self, at, **k):
        return rc.stream_state(REC, TT, k.pop("obs", OBS), at, 60, **k)

    def test_each_condition_has_its_own_state(self):
        got = [rc.stream_state(REC, TT, OBS, at, 60)["state"] for _, at in render.CASES]
        self.assertEqual(got, ["measured", "not_installed", "sensor_replaced", "missing", "stale", "bad", "uncertain", "identity_conflict"])
        self.assertEqual(self.state("2027-02-28T12:00:10Z", calibration_due={"cp:ser:u-rtd-1": "2027-02-01T00:00:00Z"})["state"], "calibration_expired")

    def test_no_value_without_support(self):
        for _, at in render.CASES:
            r = self.state(at)
            self.assertEqual(r["value"] is not None, r["state"] in ("measured", "uncertain", "sensor_replaced"))

    def test_late_arrival_not_visible_early(self):
        late = [{**OBS[0], "ingest_time": "2027-02-28T12:05:00Z"}]
        self.assertEqual(self.state("2027-02-28T12:00:10Z", obs=late)["state"], "missing")

    def test_model_state(self):
        at = "2027-02-01T00:00:00Z"
        self.assertEqual(rc.model_state(REC, "cp:sim:loop-s2", at)["state"], "model_uncorrelated")
        rec = copy.deepcopy(REC)
        next(r for r in rec if r["id"] == "e:mod-1")["to"] = "cp:rev:SYN-GW/B"
        self.assertEqual(rc.model_state(rec, "cp:sim:loop-s2", at)["state"], "model_stale")

    def test_board_swap_changes_identity_epoch(self):
        board = lambda i, epoch, **k: {"record": "edge", "id": i, "version": 1, "recorded_at": "2027-05-01T00:00:00Z", "type": "assembled_into", "from": f"cp:ser:{i[2:]}",
                                       "to": "cp:ser:u-rtd-2", "identity_epoch": epoch, **k}
        unit = lambda n: {**next(r for r in REC if r["id"] == "cp:ser:u-pcb-1"), "id": f"cp:ser:{n}", "serial_number": n, "recorded_at": "2027-05-01T00:00:00Z"}
        rec = REC + [unit("b1"), unit("b2"), board("e:b1", 1, valid_from="2027-03-01T10:12:00Z", valid_to="2027-03-05T11:00:00Z"), board("e:b2", 2, valid_from="2027-03-05T11:30:00Z")]
        shown = lambda epoch, **k: rc.stream_state(rec, TT, [rc.from_platform(rec, {**self.PLATFORM, "identity_epoch": epoch, **k})], "2027-03-05T12:00:10Z", 86400)["state"]
        self.assertEqual((shown(2), shown(1)), ("measured", "identity_conflict"))
        # Taken before the swap but received after it: judged by when it was taken.
        self.assertEqual(shown(1, event_time="2027-03-05T10:00:00Z"), "measured")

    def test_attestation(self):
        digest = {r["id"]: r["digest"] for r in REC if r["id"].startswith("cp:rel:")}
        def state(at, rel, err=60, slot="active"):
            node = {"record": "node", "id": "cp:tst:att-1", "version": 1, "recorded_at": "2027-05-20T00:00:00Z", "kind": "test", "occurred_at": at, "outcome": "inconclusive",
                    "evidence_class": "observed", "attestation": {"clock_error_s": err, "sequence": 4, "slot": slot, "digest": digest.get(rel, "0" * 64)}}
            rec = REC + [node, {"record": "edge", "id": "e:att-1", "version": 1, "recorded_at": "2027-05-20T00:00:00Z", "type": "performed_on", "from": "cp:tst:att-1", "to": "cp:ser:u-pcb-1"}]
            self.assertEqual(g.validate(rec), [])
            return rc.attestation_state(rec, "cp:tst:att-1")
        self.assertEqual(state("2027-03-15T02:30:00Z", "cp:rel:agg-fw/1.1.0"), "match")
        self.assertEqual(state("2027-03-15T02:30:00Z", "cp:rel:agg-fw/1.0.0"), "mismatch")
        self.assertEqual(state("2027-03-15T02:30:00Z", "cp:rel:agg-fw/1.0.0", err=3600), "ambiguous")
        self.assertEqual(state("2027-03-15T02:30:00Z", None, err=3600), "mismatch")
        self.assertEqual(state("2027-03-15T02:30:00Z", "cp:rel:agg-fw/1.1.0", slot="B"), "no_record")

    def test_drift(self):
        self.assertEqual(rc.drift([(25.5, 25), (25.6, 25), (25.4, 25)], 0.3)["state"], "drift")
        self.assertEqual(rc.drift([(25.5, 25)], 0.3)["state"], "insufficient_data")


    PLATFORM = {"schema": "cp.observation/1.0", "site_id": "s01", "asset_id": "cp:ser:u-rtd-2", "identity_epoch": 1, "installation_id": "in-rtd-2", "signal": "supply_water_temperature",
                "kind": "gauge", "unit": "Cel", "value": 25.1, "event_time": "2027-03-05T12:00:00Z", "ingest_time": "2027-03-05T12:00:00Z", "quality": "GOOD", "reasons": [],
                "source": {"protocol": "MODBUS", "gateway_id": "gw-1", "point": "40001", "mapping_rev": "m1"}, "epoch": 1, "seq": 9, "calibration_rev": "cal-7"}

    def test_platform_observation(self):
        at = "2027-03-05T12:00:10Z"
        shown = lambda *obs: self.state(at, obs=[rc.from_platform(REC, {**self.PLATFORM, **o}) for o in obs])
        self.assertEqual((shown({})["state"], shown({})["value"]), ("measured", 25.1))
        self.assertEqual(shown({"quality": "BAD", "value": None, "reasons": ["open_circuit"]})["note"], "open_circuit")
        self.assertEqual(shown({"asset_id": "cp:ser:u-rtd-1"})["state"], "identity_conflict")
        # A restarted gateway counts from the start again; its epoch keeps the order right.
        self.assertEqual(shown({}, {"epoch": 2, "seq": 1, "schema": "cp.observation/1.1", "value": 25.4})["value"], 25.4)
        for change, why in [({"installation_id": "in-nope"}, "UNKNOWN_INSTALLATION"), ({"signal": "flow"}, "NO_SINGLE_STREAM"), ({"unit": "K"}, "UNIT_MISMATCH"),
                            ({"schema": "cp.observation/2.0"}, "SCHEMA_NOT_SUPPORTED"), ({"value": None}, "VALUE_CONTRADICTS_QUALITY"), ({"quality": "BAD"}, "VALUE_CONTRADICTS_QUALITY")]:
            with self.subTest(why), self.assertRaisesRegex(ValueError, why):
                rc.from_platform(REC, {**self.PLATFORM, **change})


class Api(unittest.TestCase):
    def test_no_write_route(self):
        for method in ("POST", "PUT", "PATCH", "DELETE"):
            for url in ("/twin/events", "/twin/diff", "/twin/" + TT):
                self.assertEqual(api.handle(REC, method, url)[0], 405)
        self.assertEqual(api.handle(REC, "POST", "/twin/" + TT + "/setpoint")[0], 405)
        self.assertEqual(api.handle(REC, "POST", "/commands")[0], 404)

    def test_replay_preserves_identity(self):
        url = "/twin/" + TT + "?asOf=2027-02-01T00:00:00Z"
        before = api.handle([r for r in REC if r["recorded_at"] < "2027-03-01T00:00:00Z"], "GET", url)
        self.assertEqual(before, api.handle(REC, "GET", url))
        self.assertEqual(before[1]["view"]["installed"]["serial_number"], "RT-0001")

    def test_errors(self):
        for url, want in [("/twin/" + TT, (400, "PARAMETER_REQUIRED")), ("/twin/cp:pos:nope?asOf=2027-01-01T00:00:00Z", (404, "UNKNOWN_ID")),
                          ("/twin/" + TT + "?asOf=2027-01-01T00:00:00", (400, "INVALID_PARAMETER"))]:
            s, b = api.handle(REC, "GET", url)
            self.assertEqual((s, b["error"]["code"]), want)
        self.assertEqual(api.handle(REC, "GET", "/twin/" + TT + "?asOf=2027-02-01T00:00:00Z", scopes=())[0], 403)

    def test_events_and_diff(self):
        s, b = api.handle(REC, "GET", "/twin/events?since=2027-03-15T00:00:00Z&until=2027-03-16T00:00:00Z")
        self.assertEqual((s, [e["record"] for e in b["events"]]), (200, ["e:run-fw-1", "e:run-fw-2", "e:run-fw-2", "e:run-fw-3"]))
        s, b = api.handle(REC, "GET", "/twin/diff?id=cp:pos:s01&from=2027-02-01T00:00:00Z&to=2027-03-10T00:00:00Z")
        self.assertEqual([c["position"] for c in b["changes"]], [TT])

    def test_view_is_static(self):
        page = render.page(REC, OBS)
        for tag in ("<script", "<form", "<button", "http://", "https://"):
            self.assertNotIn(tag, page)


if __name__ == "__main__":
    unittest.main()
