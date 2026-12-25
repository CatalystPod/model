"""CP-F3 acceptance checks. Keys are derived from fixed public bytes and protect nothing."""
import hashlib
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1] / "firmware"
sys.path.insert(0, str(HERE))
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey  # noqa: E402
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat  # noqa: E402
from fw import update as u  # noqa: E402

PRIV = {n: Ed25519PrivateKey.from_private_bytes(hashlib.sha256(b"synthetic test key " + n.encode()).digest()) for n in ("rel-1", "rel-2", "recovery", "root", "stranger")}
PUB = {n: k.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw) for n, k in PRIV.items()}
REV = "cp:rev:SYN-PCB-AGG/B"


def image(version, counter=1, key="rel-1", target=REV, requires=None, sign_with=None):
    data = f"synthetic image {version}".encode()
    body = {"manifest_version": 1, "release_id": f"cp:rel:agg-fw/{version}", "version": version, "security_counter": counter, "target_revisions": [target],
            "image": {"size_bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}, "requires": requires or {"bootloader": "1.0.0"}, "health_deadline_s": 120, "key_id": key}
    return {"bundle": {"body": body, "signature": PRIV[sign_with or key].sign(u.canonical(body))}, "data": data}


def device(cls=u.Device):
    return cls(REV, {k: PUB[k] for k in ("rel-1", "rel-2", "recovery")}, PUB["root"], image("1.0.0"), image("0.9.0", counter=99, key="recovery"), {"bootloader": "1.0.0"})


def revoke(key, signer="root", **more):
    body = {"revoke": True, "key_id": key, **more}
    return {"body": body, "signature": PRIV[signer].sign(u.canonical(body))}


def version(d):
    return d.running["bundle"]["body"]["version"]


class Rejections(unittest.TestCase):
    def test_each_bad_input_has_its_own_reason_and_changes_nothing(self):
        good = image("1.1.0")
        tampered = json.loads(json.dumps(good["bundle"]["body"])); tampered["target_revisions"] = [REV, "cp:rev:OTHER/A"]
        cases = {"BAD_SIGNATURE": image("1.1.0", sign_with="stranger"), "UNKNOWN_KEY": image("1.1.0", key="stranger"), "WRONG_TARGET": image("1.1.0", target="cp:rev:SYN-PCB-AGG/A"),
                 "CORRUPT_IMAGE": {**good, "data": b"X" + good["data"][1:]}, "ROLLBACK_BLOCKED": image("0.1.0", counter=0), "DEPENDENCY_NOT_MET": image("1.1.0", requires={"bootloader": "2.0.0"}),
                 "REVOKED_KEY": good}
        for why, img in cases.items():
            with self.subTest(why):
                d = device(); d.boot()
                if why == "REVOKED_KEY":
                    d.revoke(revoke("rel-1"))
                before = (dict(d.state), dict(d.slots))
                with self.assertRaisesRegex(u.Rejected, why):
                    d.install(**img)
                self.assertEqual(before, (d.state, d.slots))
                self.assertEqual(d.log[-1]["detail"]["reason"], why)
                d.boot(); self.assertEqual(version(d), "1.0.0")
        with self.assertRaisesRegex(u.Rejected, "BAD_SIGNATURE"):
            device().install({"body": tampered, "signature": good["bundle"]["signature"]}, good["data"])

    def test_revocation_needs_root(self):
        with self.assertRaisesRegex(u.Rejected, "BAD_SIGNATURE"):
            device().revoke(revoke("rel-1", signer="rel-2"))

    def test_retained_image_boots_unless_the_counter_was_raised(self):
        for counter, want in ((1, ("1.0.0", "confirmed")), (2, ("0.9.0", "recovery"))):
            with self.subTest(counter=counter):
                d = device(); d.install(**image("1.1.0", counter=counter)); d.boot(); d.confirm()
                d.slots["B"]["data"] = b"damaged"
                d.boot()
                self.assertEqual((version(d), d.running["mode"]), want)

    def test_replace_by_date_reports_and_never_stops_the_only_image(self):
        d = device(); d.revoke(revoke("rel-1", replace_by="2027-06-01T00:00:00Z")); d.boot()
        self.assertFalse(d.overdue("2027-05-31T23:59:59Z"))
        self.assertTrue(d.overdue("2027-06-01T00:00:00Z"))
        d.boot(); self.assertEqual((version(d), d.running["mode"]), ("1.0.0", "confirmed"))
        d.install(**image("1.2.0", key="rel-2")); d.boot(); d.confirm()
        self.assertFalse(d.overdue("2027-07-01T00:00:00Z"))

    def test_revocation_does_not_brick_and_retires_old_image(self):
        d = device(); d.revoke(revoke("rel-1")); d.boot()
        self.assertEqual(version(d), "1.0.0")  # still the only confirmed image
        d.install(**image("1.2.0", key="rel-2")); d.boot(); d.confirm()
        self.assertEqual(d.state["confirmed"], ["A", "B"])
        d.slots[d.state["active"]]["data"] = b"damaged"
        d.boot()  # the old slot was signed by the revoked key, so it is not a fallback
        self.assertEqual(d.running["mode"], "recovery")


class Boot(unittest.TestCase):
    def test_repeated_boot_failure_reverts(self):
        d = device(); d.install(**image("1.1.0", counter=2))
        for _ in range(u.TRIES):
            d.boot(); self.assertEqual((version(d), d.running["mode"]), ("1.1.0", "trial"))
        d.boot()
        self.assertEqual((version(d), d.running["mode"], d.state["counter"]), ("1.0.0", "confirmed", 1))
        self.assertEqual(d.log[-1]["event"], "update_reverted")

    def test_failed_trial_is_never_a_fallback(self):
        d = device(); d.install(**image("1.1.0"))
        for _ in range(u.TRIES + 1):
            d.boot()
        d.slots["A"]["data"] = b"damaged"; d.boot()
        self.assertEqual(d.running["mode"], "recovery")

    def test_recovery_accepts_only_authorised_compatible_images(self):
        d = device(); d.slots["A"]["data"] = b"damaged"; d.boot()
        self.assertEqual(d.running["mode"], "recovery")
        for bad in (image("1.1.0", sign_with="stranger"), image("1.1.0", target="cp:rev:X/A"), image("0.1.0", counter=0)):
            with self.assertRaises(u.Rejected):
                d.install(**bad)
        d.install(**image("1.1.0")); d.boot(); d.confirm(); d.boot()
        self.assertEqual((version(d), d.running["mode"]), ("1.1.0", "confirmed"))


class PowerCuts(unittest.TestCase):
    """Cut power before every persistent write, then again before every write of the recovery."""

    def scenario(self, d, healthy, revoke_first):
        d.boot()
        if revoke_first:
            d.revoke(revoke("rel-1"))
        d.install(**image("1.1.0", counter=2, key="rel-2"))
        for _ in range(u.TRIES + 1):
            d.boot()
            if healthy:
                d.confirm()

    def settle(self, d, healthy):
        """Reboot as the field would: the application confirms only when healthy."""
        for _ in range(u.TRIES + 2):
            try:
                d.boot()
                if healthy:
                    d.confirm()
            except u.PowerLoss:
                pass

    def check(self, d, before, counters):
        self.assertIsNotNone(d.running, "device did not boot")
        self.assertIn(version(d), ("1.0.0", "1.1.0") if before else ("1.0.0",))
        self.assertEqual(d.running["mode"], "confirmed")
        d.verify(d.running["bundle"], d.slots[d.running["slot"]]["data"], allow_revoked=True)
        self.assertEqual(counters, sorted(counters))
        self.assertEqual(d.state["counter"], 2 if version(d) == "1.1.0" else 1)
        server = u.AuditServer(); d.sync(server); self.assertEqual(len(server.entries), len(d.log))

    def test_every_single_and_double_cut(self):
        runs = 0
        # (healthy before the cut, healthy after it). The mixed case is the one that
        # exposes a counter raised too early: the image then has to be reverted.
        for before, after in ((True, True), (False, False), (True, False)):
            for rev in (True, False):
                probe = device(); self.scenario(probe, before, rev); total = probe.writes
                for first in range(total + 1):
                    for second in [None, *range(0, 12)]:
                        d = device(); d.cut_at = first; seen = [d.state["counter"]]
                        try:
                            self.scenario(d, before, rev)
                        except u.PowerLoss:
                            pass
                        seen.append(d.state["counter"])
                        d.cut_at = None if second is None else d.writes + second
                        self.settle(d, after); d.cut_at = None; self.settle(d, after)
                        seen.append(d.state["counter"])
                        self.check(d, before, seen); runs += 1
                        # Whatever happened, a healthy release can still be installed afterwards.
                        d.install(**image("1.2.0", counter=2, key="rel-2")); d.boot(); d.confirm(); d.boot()
                        self.assertEqual((version(d), d.running["mode"]), ("1.2.0", "confirmed"))
        self.assertGreater(runs, 1000)
        type(self).runs = runs


class CounterFirst(u.Device):
    """The ordering MCUboot once had: counter raised before the image is confirmed."""
    def confirm(self):
        if self.running and self.running["mode"] == "trial":
            self._set(counter=max(self.state["counter"], self.running["bundle"]["body"]["security_counter"]))
        super().confirm()


class AttemptAfterRun(u.Device):
    """Boot attempt never spent, so a crashing image is retried for ever."""
    def boot(self):
        p = self.state["pending"]
        if p and p["tries"] > 0 and self._slot_ok(p["slot"]):
            return self._run(p["slot"], "trial")
        return super().boot()


class NoErase(u.Device):
    """Marks the update pending without checking what was written."""
    def install(self, bundle, data):
        self._write(); self.slots["B"] = {"bundle": bundle, "data": b""}
        self._set(active="B", pending=None)
        for i in range(0, len(data), u.CHUNK):
            self._write(); self.slots["B"]["data"] += data[i:i + u.CHUNK]


class SeededFaults(unittest.TestCase):
    """The power-cut test must fail on designs known to be wrong."""
    def test_faults_are_caught(self):
        for cls in (CounterFirst, AttemptAfterRun, NoErase):
            with self.subTest(cls.__name__):
                original = globals()["device"]
                globals()["device"] = lambda: original(cls)
                try:
                    with self.assertRaises((AssertionError, u.Rejected)) as caught:
                        PowerCuts("test_every_single_and_double_cut").test_every_single_and_double_cut()
                    self.assertNotIn("1000", str(caught.exception), "failed on the case count, not on the fault")
                finally:
                    globals()["device"] = original


class Audit(unittest.TestCase):
    def test_offline_then_repeat_then_tamper(self):
        d, s = device(), u.AuditServer(); d.boot()
        d.revoke(revoke("rel-1")); d.install(**image("1.1.0", key="rel-2")); d.boot(); d.confirm()  # all offline
        d.sync(s, lose_ack=True); d.sync(s)
        self.assertEqual([e["event"] for e in s.entries], ["key_revoked", "update_staged", "update_confirmed"])
        with self.assertRaisesRegex(u.Rejected, "AUDIT_GAP"):
            u.AuditServer().receive(d.log[1:])
        forged = [dict(e) for e in d.log]; forged[1]["detail"] = {"release": "cp:rel:other/1"}
        with self.assertRaisesRegex(u.Rejected, "AUDIT_ALTERED"):
            u.AuditServer().receive(forged)


class Schema(unittest.TestCase):
    def test_manifest_and_example(self):
        try:
            import jsonschema
        except ImportError:
            self.skipTest("jsonschema not installed")
        v = jsonschema.Draft202012Validator(json.loads((HERE / "schemas/manifest.schema.json").read_text()))
        body = image("1.1.0", counter=2)["bundle"]["body"]
        self.assertEqual(list(v.iter_errors(body)), [])
        self.assertEqual(json.loads((HERE / "examples/manifest.json").read_text()), body)
        for k in body:
            self.assertTrue(list(v.iter_errors({a: b for a, b in body.items() if a != k})), k)


if __name__ == "__main__":
    unittest.main()
