import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "reference"))
import cpauto  # noqa: F401,E402
from cpauto import diagnosis as d  # noqa: E402
from cpref.common import schema_errors  # noqa: E402


class G2(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = d.run()

    def test_every_family_has_three_examples_per_method(self):
        got = {(e["family"], e["example"], e["method"]): e["result"] for e in self.r["examples"]}
        self.assertEqual(len(got), 18)
        want = {"positive": "SUSPECTED", "benign_context": "NOT_SUSPECTED", "missing": "ABSTAIN"}
        for (_, example, _), result in got.items():
            self.assertEqual(result, want[example])

    def test_missing_context_never_alerts(self):
        for m in self.r["held_out"].values():
            self.assertEqual((m["alerts_by_kind"]["missing"], m["alerts_by_kind"]["missing_intermittent"]), (0, 0))

    def test_abstains_whenever_coverage_is_low(self):
        for fam in d.P["families"]:
            ep = d.episode(fam, "missing", 40)
            for h in range(150, 241, 6):
                for method in d.METHODS.values():
                    self.assertEqual(method(ep, h)["result"], "ABSTAIN")

    def test_seed_sets_do_not_overlap(self):
        self.assertFalse(set(range(*d.P["development_seeds"])) & set(range(*d.P["held_out_seeds"])))

    def test_no_method_qualifies(self):
        """Guards the written decision: if this changes, decisions/G2.md must be revisited."""
        for m in self.r["held_out_meets_targets"].values():
            self.assertFalse(all(m.values()))

    def test_records_match_contract_and_claim_synthetic(self):
        for kind in ("positive", "benign_shift", "missing"):
            for method in d.METHODS:
                r = d.record(d.episode("sensor_drift", kind, 50), method, 200)
                self.assertEqual(schema_errors("diagnosis", r), [])
                self.assertEqual(r["claim_basis"], "SYNTHETIC")

    def test_deterministic(self):
        self.assertEqual(d.episode("filter_clogging", "positive", 3), d.episode("filter_clogging", "positive", 3))


if __name__ == "__main__":
    unittest.main()
