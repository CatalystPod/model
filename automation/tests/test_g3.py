import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "reference"))
import cpauto  # noqa: F401,E402
from cpauto import scheduling as s  # noqa: E402
from cpref.common import schema_errors  # noqa: E402


class G3(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = s.run()
        cls.rows = {(x["policy"], x["trace"]): x for x in cls.r["rows"]}

    def test_every_policy_and_trace_reported(self):
        self.assertEqual(len(self.rows), 20)

    def test_dispositions(self):
        d = {k: (v["disposition"], v["reasons"]) for k, v in self.r["disposition"].items()}
        self.assertEqual(d["predictive_unbounded"], ("REJECTED", ["RESERVE_BREACHED"]))
        self.assertEqual(d["predictive_no_fallback"], ("REJECTED", ["NO_DETERMINISTIC_FALLBACK"]))
        for name in ("fixed_priority", "rule_based", "predictive"):
            self.assertEqual(d[name], ("ELIGIBLE_FOR_SHADOW", []))

    def test_hard_violation_rejects_whatever_it_saves(self):
        rows = [dict(self.rows[("rule_based", "normal")], hard_violations=1, cost=0.0)]
        self.assertEqual(s.disposition(rows)["rule_based"]["disposition"], "REJECTED")

    def test_disconnected_equals_fallback(self):
        a, b = self.rows[("fixed_priority", "disconnected")], self.rows[("rule_based", "disconnected")]
        self.assertTrue(b["fallback_used"])
        self.assertEqual((a["starts"], a["cost"]), (b["starts"], b["cost"]))

    def test_jobs_are_conserved(self):
        for x in self.rows.values():
            if x["status"] == "RAN":
                self.assertEqual(x["completed"] + len(x["missed"]), len(s.FX["jobs"]))
                self.assertLessEqual(x["accepted_work_kwh"] + s.S["base_it_kw"] * 24, x["it_kwh"] + 1e-6)

    def test_firm_work_fits_after_feed_loss(self):
        for name in ("fixed_priority", "rule_based", "predictive"):
            self.assertFalse(set(self.rows[(name, "constrained")]["missed"]) & {"a", "e"})   # the non-preemptible jobs

    def test_recommendation_contract(self):
        for t in s.FX["traces"]:
            r = s.recommendation("rule_based", t, "2027-01-15T00:00:00Z")
            self.assertEqual(schema_errors("recommendation", r), [])
        self.assertEqual(r["inputs"]["tariff"], "MISSING")


if __name__ == "__main__":
    unittest.main()
