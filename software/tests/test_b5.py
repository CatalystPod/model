import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "reference"))
from cpref import trace_b5  # noqa: E402
from cpref.common import schema_errors  # noqa: E402
from cpref.incidents import Desk, watch_site  # noqa: E402

T = trace_b5.T0


class B5(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = trace_b5.run()
        cls.s = dict(map(tuple, cls.r["steps"]))

    def test_burst(self):
        self.assertEqual(self.r["opened_by_burst"],
                         [("inc-0001", "cooling.low_flow", 100), ("inc-0002", "power.phase_loss", 1)])

    def test_acknowledgement_is_not_repair(self):
        self.assertEqual(self.s["close_after_acknowledge"], "NOT_RESOLVED")

    def test_handover_needs_acceptance(self):
        self.assertEqual((self.s["owner_before_accept"], self.s["handover_accept"]), ("op-day", "ACCEPTED"))

    def test_access_and_suppression_rules(self):
        self.assertEqual([self.s[k] for k in ("access_self_approval", "access_without_permit", "suppress_protection", "suppress_everything")],
                         ["APPROVER_NOT_ELIGIBLE", "PERMIT_REQUIRED", "CLASS_NEVER_SUPPRESSED", "SCOPE_TOO_WIDE"])
        self.assertIsNone(self.s["suppressed_alarm_incident"])
        self.assertIsNotNone(self.s["unscoped_asset_incident"])
        self.assertEqual(self.r["suppressed_records"], 1)

    def test_verification(self):
        self.assertEqual([self.s[k] for k in ("finish_without_evidence", "verify_by_performer", "verify_while_active", "verify_while_signal_lost",
                                              "verify_failed", "verify_passed")],
                         ["EVIDENCE_REQUIRED", "VERIFIER_NOT_INDEPENDENT", "CONDITION_NOT_CLEAR", "CONDITION_NOT_CLEAR",
                          "VERIFICATION_FAILED", "VERIFIED"])
        self.assertEqual(self.r["state_after_failed_verification"], "OPEN")

    def test_reopen_is_audited_and_keeps_deadline(self):
        self.assertEqual((self.r["final_state"], self.r["reopen_count"]), ("OPEN", 2))
        events = [t["event"] for t in self.r["timeline"]]
        self.assertIn("REOPENED VERIFICATION_FAILED wo-0001", events)
        self.assertIn("REOPENED CONDITION_RETURNED", events)
        self.assertEqual(self.r["sla"]["resolve_by"], "2027-01-15T08:00:00Z")
        self.assertIn(["inc-0001", "RESOLVE"], self.r["breaches_at_9h"])

    def test_expired_suppression_raises(self):
        self.assertEqual(len(self.r["incidents_from_expired_suppression"]), 1)

    def test_records_match_contracts(self):
        d = self.r["_desk"]
        for i in d.incidents.values():
            self.assertEqual(schema_errors("incident", i), [])
        for o in d.orders.values():
            self.assertEqual(schema_errors("work-order", o), [])

    def test_replacement_starts_a_new_incident(self):
        d = Desk("site-a")
        a = d.alarm("asset-x", 1, "fan", "SEV3", T)
        self.assertNotEqual(a, d.alarm("asset-x", 2, "fan", "SEV3", T))

    def test_life_safety_alarm_cannot_be_downgraded(self):
        d = Desk("site-a")
        for c in ("fire.smoke", "gas.battery", "agent.release", "refrigerant.leak", "co.high"):
            i = d.incidents[d.alarm("asset-room", 1, c, "SEV4", T)]
            self.assertEqual((i["severity"], i["sla"]["acknowledge_by"]), ("SEV0", "2027-01-15T00:01:00Z"))
            self.assertEqual(schema_errors("incident", i), [])

    def test_never_suppressed(self):
        d = Desk("site-a")
        w = d.order("asset-x", 1, "x", "op", None)
        for c in ("fire.a", "gas.a", "agent.a", "refrigerant.a", "co.a", "protection.a", "safeguard.a", "leak.a", "access.forced",
                  "site.silent", "person.trapped"):
            self.assertEqual(d.suppress(["asset-x"], [c], T, "2027-01-15T01:00:00Z", w, "lead", "op"), "CLASS_NEVER_SUPPRESSED")

    def test_site_silence(self):
        s = self.r["site_silence"]
        self.assertEqual([x["answer"] for x in s["steps"]], ["IN_CONTACT", "WAN_LOST", "ATTEND_IN_PERSON", "IN_CONTACT"])
        # Contact coming back clears the condition, but a person must still resolve the incident.
        self.assertEqual({(i["fault_class"], i["severity"], i["condition"], i["state"]) for i in s["incidents"]},
                         {("site.wan_lost", "SEV2", "CLEAR", "OPEN"), ("site.silent", "SEV1", "CLEAR", "OPEN")})
        self.assertEqual(watch_site(Desk("site-b"), None, None, 300, T), "ATTEND_IN_PERSON")

    def test_unacknowledged_breach_and_lost_signal(self):
        d = Desk("site-a")
        a = d.alarm("asset-x", 1, "fan", "SEV1", T)
        d.alarm("asset-x", 1, "fan", "SEV1", "2027-01-15T00:01:00Z", "UNKNOWN")
        self.assertEqual(d.incidents[a]["state"], "OPEN")
        self.assertEqual(d.breaches("2027-01-15T00:06:00Z"), [(a, "ACKNOWLEDGE")])


if __name__ == "__main__":
    unittest.main()
