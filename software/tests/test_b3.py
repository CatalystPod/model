import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "reference"))
from cpref import telemetry as t  # noqa: E402
from cpref import trace_b3  # noqa: E402
from cpref.common import plus, schema_errors  # noqa: E402

FX = trace_b3.FX
MAPS = {"redfish": t.from_redfish, "opcua": t.from_opcua, "modbus": t.from_modbus}
UNITS = {("asset-mtr-main", "energy_total"): "kW.h"}


class Mapping(unittest.TestCase):
    def test_protocol_cases(self):
        for c in FX["protocol_cases"]:
            with self.subTest(case=c["id"]):
                o = MAPS[c["map"]](c["input"], c["point"], FX["base"], FX["hour"])
                self.assertEqual(schema_errors("observation", o), [])
                self.assertEqual((o["quality"], o["reasons"]), (c["quality"], c["reasons"]))
                if c["value"] is None:
                    self.assertIsNone(o["value"])
                else:
                    self.assertAlmostEqual(o["value"], c["value"])

    def test_value_is_null_only_when_bad(self):
        row = trace_b3.counter(60)[0]
        for quality in ("GOOD", "UNCERTAIN", "BAD"):
            for value in (1.0, None):
                o = {**row, "quality": quality, "value": value, "reasons": [] if quality == "GOOD" else ["X"]}
                self.assertEqual(not schema_errors("observation", o), (value is None) == (quality == "BAD"), (quality, value))

    def test_writes_are_not_in_the_allowlist(self):
        for proto, op in [("MODBUS", 5), ("MODBUS", 6), ("MODBUS", 15), ("MODBUS", 16), ("MODBUS", 22), ("MODBUS", 23),
                          ("OPC_UA", "Write"), ("OPC_UA", "Call"), ("REDFISH", "PATCH"), ("REDFISH", "POST"), ("SNMP", "SET")]:
            self.assertFalse(t.operation_allowed(proto, op))
        self.assertTrue(t.operation_allowed("MODBUS", 4))


class Ingest(unittest.TestCase):
    def setUp(self):
        self.i = t.Ingest(UNITS)
        self.rows = trace_b3.counter(60)

    def test_duplicate_adds_no_energy(self):
        for r in self.rows + copy.deepcopy(self.rows):
            self.i.accept(r)
        self.assertEqual(len(self.i.stored), 13)
        self.assertEqual(trace_b3.hour(self.i.series("asset-mtr-main", "energy_total"))["kwh"], 60)

    def test_reused_sequence(self):
        self.i.accept(self.rows[0])
        self.assertEqual(self.i.accept(dict(self.rows[0], value=5.0)), "SEQUENCE_REUSED")

    def test_wrong_unit_is_null_and_keeps_raw(self):
        self.assertEqual(self.i.accept(dict(self.rows[0], unit="W.h")), "STORED_BAD")
        o = self.i.stored[0]
        self.assertEqual((o["value"], o["raw_value"]), (None, 1000.0))

    def test_clock_jumps(self):
        self.i.accept(self.rows[3])
        ahead = dict(self.rows[4], event_time=plus(FX["hour"], 86400))
        self.assertEqual(self.i.accept(ahead), "STORED_UNCERTAIN")
        self.assertIn("CLOCK_AHEAD", self.i.stored[-1]["reasons"])
        back = dict(self.rows[5], event_time=self.rows[0]["event_time"])
        self.i.accept(back)
        self.assertIn("CLOCK_BACKWARD", self.i.stored[-1]["reasons"])
        self.assertEqual(len(self.i.series("asset-mtr-main", "energy_total")), 1)
        self.assertEqual(self.i.accept(self.rows[6]), "STORED_GOOD")   # recovers without poisoning later samples

    def test_schema_blocks_bad_with_value(self):
        self.assertEqual(self.i.accept(dict(self.rows[0], quality="BAD", reasons=["X"])), "SCHEMA_INVALID")


class Energy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = trace_b3.run()

    def test_gaps_never_become_zero(self):
        h = self.r["hours"]
        self.assertEqual((h["complete"]["kwh"], h["complete"]["status"]), (110.6, "COMPLETE"))
        self.assertEqual(h["missing_interval_inside_hour"]["kwh"], 110.6)
        self.assertIn("GAP_BRIDGED", h["missing_interval_inside_hour"]["flags"])
        for name in ("missing_boundary_sample", "counter_reset", "no_samples"):
            self.assertIsNone(h[name]["kwh"], name)
        self.assertLess(h["counter_reset"]["lower_bound_kwh"], 110.6)
        self.assertGreater(h["counter_reset"]["lower_bound_kwh"], 0)

    def test_rollover_needs_declared_modulus(self):
        rows = trace_b3.counter(60, start=99970)
        for r in rows:
            r["value"] %= 100000
        self.assertAlmostEqual(trace_b3.hour(rows, rollover_kwh=100000)["kwh"], 60)
        self.assertIsNone(trace_b3.hour(rows)["kwh"])

    def test_meter_replacement_is_not_bridged(self):
        rows = trace_b3.counter(60)
        for r in rows[6:]:
            r["installation_id"], r["value"] = "inst-2", r["value"] + 500
        got = trace_b3.hour(rows)
        self.assertIsNone(got["kwh"])
        self.assertIn("METER_REPLACED", got["flags"])

    def test_balance(self):
        full = self.r["balance_complete"]
        self.assertTrue(all(n["status"] == "BALANCED" for n in full["nodes"]))
        self.assertEqual((full["site_kwh"], full["it_kwh"], full["hourly_energy_ratio"]), (110.6, 80.0, 1.3825))
        self.assertIsNone(self.r["balance_missing_child"]["hourly_energy_ratio"])
        self.assertEqual(self.r["balance_meter_error"]["nodes"][0]["status"], "IMBALANCE")
        self.assertIsNone(self.r["balance_meter_error"]["hourly_energy_ratio"])
        self.assertGreater(self.r["naive_sum_of_all_meters_kwh"], 2 * full["site_kwh"])

    def test_late_data_revises(self):
        a, b, c = self.r["late_data"]
        self.assertEqual([(x["revision"], x["stage"], x["kwh"]) for x in (a, b, c)],
                         [(1, "PROVISIONAL", None), (2, "PROVISIONAL", 110.6), (2, "FINAL", 110.6)])


if __name__ == "__main__":
    unittest.main()
