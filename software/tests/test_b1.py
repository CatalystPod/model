import copy
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "reference"))
from cpref import trace_b1  # noqa: E402
from cpref.common import digest, schema_errors  # noqa: E402
from cpref.sync import (CrashInjected, Outbox, Receiver, drain_hours, lease_view, make_batch,  # noqa: E402
                        make_message)

NOW = "2027-01-15T00:00:00Z"
LATER = "2027-01-16T00:00:00Z"


def intent(seq, obj="o", base=0, rev=1, not_after=LATER, epoch=1, **kw):
    return make_message("site-a", "fleet.intent", epoch, seq, NOW, "intent.desired_state",
                        {"object": obj, "base_rev": base, "rev": rev, "not_after": not_after, "spec": {}, **kw})


def site(epoch=1, **kw):
    return Receiver("site-a", "fleet.intent", epoch, **kw)


def send(r, *msgs, now=NOW, caller="site-a"):
    return r.receive(make_batch(list(msgs), 0, "b"), caller, now)


class Trace(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t = trace_b1.run()

    def test_facts(self):
        f = self.t["facts"]
        self.assertEqual(f["created"], f["delivered_unique"] + f["shed_and_declared"])
        self.assertEqual((f["final_missing"], f["outbox_left"], f["duplicate_effects"]), ([], 0, 0))
        self.assertEqual(f["gaps"], [{"from_seq": 1201, "through_seq": 1230, "reason": "DISK_PRESSURE_LOW_PRIORITY"}])
        self.assertGreater(f["duplicate_messages_received"], 0)
        self.assertGreater(f["peak_missing_while_reordered"], 0)

    def test_intents(self):
        i = self.t["intents"]
        self.assertEqual(i["dispositions"], {"2": "ACCEPTED", "3": "EXPIRED", "4": "CONFLICT_QUARANTINED",
                                             "5": "IDENTITY_CHANGED", "6": "STALE_REVISION"})
        self.assertEqual(i["cursor_while_out_of_order"], 1)
        self.assertEqual(i["replay_statuses"], ["DUPLICATE"])
        self.assertEqual((i["reused_sequence"], i["command_message"]), ("SEQUENCE_REUSED", "MESSAGE_INVALID"))
        self.assertEqual(i["effects"], 2)
        self.assertEqual(i["objects"][0]["source"], "LOCAL")


class Rules(unittest.TestCase):
    def test_scope_and_epoch(self):
        r = site(epoch=2)
        self.assertEqual(send(r, intent(1), caller="site-b")["code"], "SITE_SCOPE")
        self.assertEqual(send(r, intent(1, epoch=1))["code"], "STALE_EPOCH")
        self.assertEqual(send(r, intent(1, epoch=3))["code"], "UNRECOGNISED_EPOCH")

    def test_epoch_needs_two_people(self):
        r = site()
        with self.assertRaises(PermissionError):
            r.advance_epoch(2, {"site_id": "site-a", "epoch": 2, "approved_by": ["a", "a"]})
        r.advance_epoch(2, {"site_id": "site-a", "epoch": 2, "approved_by": ["a", "b"]})
        self.assertEqual((r.epoch, r.cursor), (2, 0))
        self.assertEqual(send(r, intent(1, epoch=1))["code"], "STALE_EPOCH")

    def test_crash_is_atomic_across_restart(self):
        with tempfile.TemporaryDirectory() as d:
            path = str(Path(d) / "inbox.db")
            r = site(path=path)
            r.fail_before_commit = True
            with self.assertRaises(CrashInjected):
                send(r, intent(1))
            r.db.close()
            r = site(path=path)
            self.assertEqual((r.cursor, r.count("inbox"), r.count("effect")), (0, 0, 0))
            send(r, intent(1))
            r.db.close()
            r = site(path=path)
            self.assertEqual(send(r, intent(1))["results"][0]["status"], "DUPLICATE")
            self.assertEqual(r.count("effect"), 1)

    def test_untrusted_clock_holds_without_loss(self):
        r = site()
        r.set_clock(False)
        self.assertEqual(send(r, intent(1))["cursor"], 0)
        r.set_clock(True)
        got = send(r, intent(1))
        self.assertEqual((got["cursor"], got["results"][0]["disposition"]), (1, "ACCEPTED"))

    def test_untrusted_clock_then_expired(self):
        r = site()
        r.set_clock(False)
        send(r, intent(1))
        r.set_clock(True)
        self.assertEqual(send(r, intent(1), now=LATER)["results"][0]["disposition"], "EXPIRED")

    def test_old_intent_after_restore_needs_new_approval(self):
        r = site()
        r.mark_restored("2027-01-15T02:00:00Z")
        now = "2027-01-15T03:00:00Z"
        self.assertEqual(send(r, intent(1), now=now)["results"][0]["disposition"], "REAPPROVAL_REQUIRED")
        fresh = make_message("site-a", "fleet.intent", 1, 2, "2027-01-15T02:30:00Z", "intent.desired_state",
                             {"object": "o", "base_rev": 0, "rev": 1, "not_after": LATER, "spec": {}})
        self.assertEqual(send(r, fresh, now=now)["results"][0]["disposition"], "ACCEPTED")

    def test_frozen_object_until_person_resolves(self):
        r = site()
        r.local_change("o", {"local": True})
        send(r, intent(1))
        self.assertEqual(send(r, intent(2, base=1, rev=2))["results"][0]["disposition"], "CONFLICT_QUARANTINED")
        with self.assertRaises(PermissionError):
            r.resolve("o", "agent")
        r.resolve("o", "human")
        self.assertEqual(send(r, intent(3, base=1, rev=2))["results"][0]["disposition"], "ACCEPTED")

    def test_tampered_message_does_not_advance(self):
        r = site()
        m = intent(1)
        m["body"]["rev"] = 9
        self.assertEqual(send(r, m)["cursor"], 0)

    def test_shed_only_before_sending(self):
        o = Outbox("site-a", "site.facts", 1)
        for _ in range(5):
            o.add(NOW, "fact.recorded", {})
        o.batches(2)
        with self.assertRaises(ValueError):
            o.shed(2, 3, NOW, "x")

    def test_gap_cannot_hide_a_stored_message(self):
        r = Receiver("site-a", "site.facts", 1)
        fact = make_message("site-a", "site.facts", 1, 2, NOW, "fact.recorded", {})
        gap = make_message("site-a", "site.facts", 1, 1, NOW, "gap.declared", {"through_seq": 3, "reason": "x"})
        r.receive(make_batch([fact], 0, "a"), "site-a", NOW)
        r.receive(make_batch([gap], 0, "b"), "site-a", NOW)
        self.assertEqual(r.snapshot(NOW)["quarantine"], [{"seq": 2, "code": "LATE_AFTER_GAP"}])

    def test_snapshot_matches_contract(self):
        r = site()
        r.local_change("o", {"a": 1})
        s = r.snapshot(NOW)
        self.assertEqual(schema_errors("site-snapshot", s), [])
        self.assertEqual(s["digest"], digest(s))

    def test_minor_versions_are_accepted_major_refused(self):
        m = copy.deepcopy(intent(1))
        m["schema"] = "cp.sync.message/1.4"
        m["digest"] = digest(m)
        self.assertEqual(send(site(), m)["cursor"], 1)
        m["schema"] = "cp.sync.message/2.0"
        m["digest"] = digest(m)
        self.assertEqual(send(site(), m)["cursor"], 0)

    def test_lease_never_overlaps(self):
        for offset in range(0, 1200, 5):
            from cpref.common import plus
            v = lease_view(NOW, 900, 30, 60, plus(NOW, offset))
            self.assertFalse(v["site_may_run"] and v["fleet_may_replace"])
            if v["fleet_may_replace"]:
                self.assertTrue(v["site_must_be_stopped"])

    def test_link_too_small_never_drains(self):
        self.assertIsNone(drain_hours(4000, 400, 24, 20, 0.5))


if __name__ == "__main__":
    unittest.main()
