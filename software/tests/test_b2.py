import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "reference"))
from cpref.assets import Registry, reconcile  # noqa: E402
from cpref.common import load, merge, schema_errors  # noqa: E402

FX = load(Path(__file__).resolve().parents[1] / "fixtures" / "b2-cases.json")
T1 = "2027-02-01T08:00:00Z"


def fresh():
    r = Registry("site-a")
    for row in FX["expected"]:
        r.expect(*row)
    out = r.enroll(FX["base"])
    a = r.assets[out["asset_id"]]
    assert r.pass_test(a["asset_id"], 1, a["installations"][-1]["installation_id"], "ev-1") == "IN_SERVICE"
    return r, a


def second(case):
    ids = {} if case.get("same_request") else {"request_id": "req-2", "observed_at": T1}
    return merge(FX["base"], {**ids, **case["patch"]})


class B2(unittest.TestCase):
    def test_cases(self):
        for case in FX["cases"]:
            with self.subTest(case=case["id"]):
                r, first = fresh()
                if case.get("retire_first"):
                    r.retire(first["asset_id"], T1, "wo-1")
                got = r.enroll(second(case))
                self.assertEqual((got["status"], got["identity_epoch"], first["state"]),
                                 (case["status"], case["epoch"], case["state"]))
                for asset_id in r.assets:
                    self.assertEqual(schema_errors("asset", r.view(asset_id)), [])

    def test_replacement_inherits_nothing(self):
        r, old = fresh()
        old_cred = old["credentials"][0]["credential_id"]
        got = r.enroll(second(next(c for c in FX["cases"] if c["id"] == "B2-09")))
        new = r.assets[got["asset_id"]]
        self.assertNotEqual(new["asset_id"], old["asset_id"])
        self.assertEqual((new["test_status"], new["state"]), ("NONE", "ENROLLED_UNTESTED"))
        self.assertIsNone(r.authenticate(old_cred))
        self.assertEqual(r.authenticate(new["credentials"][0]["credential_id"]), new["asset_id"])
        # The old unit's installation cannot be used as test evidence for the new unit.
        self.assertEqual(r.pass_test(new["asset_id"], 1, old["installations"][0]["installation_id"], "ev"), "TEST_NOT_APPLICABLE")

    def test_history_stays_with_retired_serial(self):
        r, old = fresh()
        r.record(FX["location"], "2027-01-20T00:00:00Z", 1)
        got = r.enroll(second(next(c for c in FX["cases"] if c["id"] == "B2-09")))
        r.retire(old["asset_id"], T1, "wo-9")
        r.record(FX["location"], "2027-02-02T00:00:00Z", 2)
        r.record(FX["location"], "2027-01-21T00:00:00Z", 3)      # late sample from before the swap
        self.assertIsNone(r.record(FX["location"], "2026-01-01T00:00:00Z", 4))
        by = {}
        for t in r.telemetry:
            by.setdefault(t["asset_id"], []).append(t["value"])
        self.assertEqual(by, {old["asset_id"]: [1, 3], got["asset_id"]: [2]})

    def test_board_change_revokes_and_requires_retest(self):
        r, a = fresh()
        cred = a["credentials"][0]["credential_id"]
        r.enroll(second(next(c for c in FX["cases"] if c["id"] == "B2-06")))
        self.assertIsNone(r.authenticate(cred))
        self.assertEqual(r.pass_test(a["asset_id"], 1, a["installations"][-1]["installation_id"], "ev"), "TEST_NOT_APPLICABLE")
        # The removed board's key still points at this asset and cannot enrol elsewhere.
        got = r.enroll(merge(second({"patch": {}}), {"request_id": "r3", "serial": "SN-2002", "location": "site-a/x"}))
        self.assertEqual(got["status"], "KEY_BOUND_TO_OTHER_SERIAL")

    def test_held_unit_needs_a_person(self):
        r, a = fresh()
        cred = a["credentials"][0]["credential_id"]
        r.enroll(second(next(c for c in FX["cases"] if c["id"] == "B2-03")))
        self.assertIsNone(r.authenticate(cred))
        again = r.enroll(merge(FX["base"], {"request_id": "r4", "work_order": "wo-x"}))
        self.assertEqual(again["status"], "HELD_PENDING_REVIEW")
        self.assertEqual(r.release_hold(a["asset_id"], "agent", "ev"), "RELEASE_REFUSED")
        self.assertEqual(r.release_hold(a["asset_id"], "human", "ev"), "RELEASED")
        self.assertIsNone(r.authenticate(cred))
        self.assertEqual(a["state"], "ENROLLED_UNTESTED")

    def test_removed_unit_returns_with_new_credential(self):
        r, a = fresh()
        cred = a["credentials"][0]["credential_id"]
        r.remove(a["asset_id"], T1, "wo-1")
        got = r.enroll(merge(FX["base"], {"request_id": "r5", "work_order": "wo-2", "observed_at": "2027-03-01T00:00:00Z"}))
        self.assertEqual(got["status"], "MOVED_RETEST_REQUIRED")
        self.assertIsNone(r.authenticate(cred))
        self.assertEqual(r.authenticate(a["credentials"][-1]["credential_id"]), a["asset_id"])

    def test_rotation_overlaps_once(self):
        r, a = fresh()
        first = a["credentials"][0]["credential_id"]
        self.assertEqual(r.rotate(a["asset_id"]), "ROTATING")
        self.assertEqual(r.rotate(a["asset_id"]), "ROTATION_IN_PROGRESS")
        self.assertTrue(r.authenticate(first))
        r.finish_rotation(a["asset_id"])
        self.assertIsNone(r.authenticate(first))
        r.retire(a["asset_id"], T1, "wo")
        self.assertEqual(r.rotate(a["asset_id"]), "ROTATION_REFUSED")

    def test_dcim_reconciliation_reports_only(self):
        r, a = fresh()
        dcim = [{"name": "srv", "manufacturer": "ExampleCo", "serial": "SN-1001", "location": "site-a/elsewhere", "status": "active"},
                {"name": "ghost", "manufacturer": "ExampleCo", "serial": "", "location": "x", "status": "active"}]
        self.assertEqual(reconcile(r, dcim), [("SN-1001", "LOCATION_DIFFERS"), ("ghost", "ONLY_IN_DCIM")])
        self.assertEqual(reconcile(r, []), [("SN-1001", "ONLY_IN_REGISTRY")])
        self.assertEqual(a["installations"][-1]["location"], FX["location"])


if __name__ == "__main__":
    unittest.main()
