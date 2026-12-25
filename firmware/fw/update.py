"""CP-F3 reference model: A/B update with trial boot, recovery and audit log.

Models persistent writes one at a time so a test can cut power before any of
them. Keys and images are synthetic. This is not bootloader code.

Hardware assumption: a small state record is written atomically (two copies
with a checksum, newest valid copy wins). Image writes may be torn.
"""
import hashlib
import json

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

CHUNK, TRIES = 8, 3
GENESIS = "0" * 64


class PowerLoss(Exception):
    pass


class Rejected(Exception):
    pass


def canonical(body):
    return json.dumps(body, sort_keys=True, separators=(",", ":")).encode()


def ver(text):
    return tuple(map(int, text.split(".")))


def entry_hash(e):
    return hashlib.sha256(canonical({k: v for k, v in e.items() if k != "hash"})).hexdigest()


class Device:
    def __init__(self, revision, keys, root_key, factory, recovery, versions):
        self.revision, self.keys, self.root = revision, keys, root_key
        self.versions = versions
        self.recovery = recovery  # write-protected
        self.slots = {"A": {"bundle": factory["bundle"], "data": factory["data"]}, "B": None}
        self.state = {"active": "A", "pending": None, "counter": factory["bundle"]["body"]["security_counter"], "revoked": [], "replace_by": {},
                      "confirmed": ["A"]}  # slots whose image once passed its health checks
        self.log, self.synced = [], 0
        self.running, self.cut_at, self.writes = None, None, 0

    # ---- persistence ----
    def _write(self):
        if self.cut_at is not None and self.writes == self.cut_at:
            self.cut_at, self.running = None, None
            raise PowerLoss()
        self.writes += 1

    def _set(self, **k):
        self._write()
        self.state = {**self.state, **k}

    def _log(self, event, **detail):
        self._write()
        e = {"seq": len(self.log), "event": event, "detail": detail, "prev": self.log[-1]["hash"] if self.log else GENESIS}
        self.log.append({**e, "hash": entry_hash(e)})

    # ---- verification ----
    def verify(self, bundle, data=None, installing=False, allow_revoked=False):
        """Order matters: nothing in the body is trusted before the signature."""
        body = bundle["body"]
        key = self.keys.get(body.get("key_id"))
        if key is None:
            raise Rejected("UNKNOWN_KEY")
        try:
            Ed25519PublicKey.from_public_bytes(key).verify(bundle["signature"], canonical(body))
        except InvalidSignature:
            raise Rejected("BAD_SIGNATURE")
        if body["key_id"] in self.state["revoked"] and not allow_revoked:
            raise Rejected("REVOKED_KEY")
        if self.revision not in body["target_revisions"]:
            raise Rejected("WRONG_TARGET")
        if body["security_counter"] < self.state["counter"]:
            raise Rejected("ROLLBACK_BLOCKED")
        if installing and any(ver(self.versions.get(k, "0.0.0")) < ver(v) for k, v in body["requires"].items()):
            raise Rejected("DEPENDENCY_NOT_MET")
        if data is not None and (len(data) != body["image"]["size_bytes"] or hashlib.sha256(data).hexdigest() != body["image"]["sha256"]):
            raise Rejected("CORRUPT_IMAGE")

    def _slot_ok(self, name, allow_revoked=False):
        s = self.slots[name]
        if not s or s["bundle"] is None:
            return False
        try:
            self.verify(s["bundle"], s["data"], allow_revoked=allow_revoked)
            return True
        except Rejected:
            return False

    # ---- operations ----
    def install(self, bundle, data):
        try:
            self.verify(bundle, data, installing=True)
        except Rejected as r:
            self._log("update_rejected", reason=str(r), release=str(bundle["body"].get("release_id")))
            raise
        name = "B" if self.state["active"] == "A" else "A"
        self._set(pending=None, confirmed=[x for x in self.state["confirmed"] if x != name])
        self._write(); self.slots[name] = {"bundle": None, "data": b""}  # erase; the running slot is never touched
        for i in range(0, len(data), CHUNK):
            self._write(); self.slots[name]["data"] += data[i:i + CHUNK]
        self._write(); self.slots[name]["bundle"] = bundle
        if not self._slot_ok(name):
            raise Rejected("READBACK_FAILED")
        self._log("update_staged", release=bundle["body"]["release_id"])
        self._set(pending={"slot": name, "tries": TRIES})

    def boot(self):
        self.running = None
        p = self.state["pending"]
        if p:
            if p["tries"] > 0 and self._slot_ok(p["slot"]):
                self._set(pending={**p, "tries": p["tries"] - 1})  # spend the attempt before running the image
                return self._run(p["slot"], "trial")
            self._log("update_reverted", reason="attempts_exhausted" if self._slot_ok(p["slot"]) else "trial_image_invalid")
            self._set(pending=None)
        act = self.state["active"]
        if self._slot_ok(act, allow_revoked=True):
            c = self.slots[act]["bundle"]["body"]["security_counter"]
            if c > self.state["counter"]:  # power failed between confirm and counter update
                self._set(counter=c)
            return self._run(act, "confirmed")
        other = "B" if act == "A" else "A"
        if other in self.state["confirmed"] and self._slot_ok(other):  # never an image that failed its trial
            self._log("fallback_to_other_slot", slot=other)
            self._set(active=other)
            return self._run(other, "confirmed")
        self.verify(self.recovery["bundle"], self.recovery["data"], allow_revoked=True)
        self._log("recovery_started")
        self.running = {"slot": "recovery", "mode": "recovery", "bundle": self.recovery["bundle"]}
        return self.running

    def _run(self, slot, mode):
        self.running = {"slot": slot, "mode": mode, "bundle": self.slots[slot]["bundle"]}
        return self.running

    def confirm(self):
        """Called by the application after its health checks, before the deadline."""
        r = self.running
        if not r or r["mode"] != "trial":
            return
        self._set(active=r["slot"], pending=None, confirmed=sorted({*self.state["confirmed"], r["slot"]}))
        # Only after confirmation. Raising it earlier would block the revert.
        self._set(counter=max(self.state["counter"], r["bundle"]["body"]["security_counter"]))
        self._log("update_confirmed", release=r["bundle"]["body"]["release_id"])
        self.running = {**r, "mode": "confirmed"}

    def revoke(self, order):
        """Root-signed. Blocks installs at once; the confirmed image keeps booting until replaced."""
        try:
            Ed25519PublicKey.from_public_bytes(self.root).verify(order["signature"], canonical(order["body"]))
        except InvalidSignature:
            raise Rejected("BAD_SIGNATURE")
        if order["body"]["key_id"] not in self.state["revoked"]:
            key = order["body"]["key_id"]
            due = {key: order["body"]["replace_by"]} if order["body"].get("replace_by") else {}
            self._set(revoked=[*self.state["revoked"], key], replace_by={**self.state["replace_by"], **due})
            self._log("key_revoked", key_id=order["body"]["key_id"])

    def overdue(self, now):
        """Is the running image signed by a revoked key past its replace-by time? Reports only; never stops a boot."""
        due = self.running and self.state["replace_by"].get(self.running["bundle"]["body"]["key_id"])
        return bool(due and now >= due)  # both UTC, ISO 8601, ending in Z

    # ---- audit ----
    def sync(self, server, lose_ack=False):
        batch = self.log[self.synced:]
        ack = server.receive(batch)
        if not lose_ack:
            self._write(); self.synced = ack


class AuditServer:
    """Accepts repeats, refuses gaps and altered history."""
    def __init__(self):
        self.entries = []

    def receive(self, batch):
        for e in batch:
            if e["hash"] != entry_hash(e):
                raise Rejected("AUDIT_ALTERED")
            if e["seq"] < len(self.entries):
                if self.entries[e["seq"]] != e:
                    raise Rejected("AUDIT_ALTERED")
                continue
            if e["seq"] > len(self.entries) or e["prev"] != (self.entries[-1]["hash"] if self.entries else GENESIS):
                raise Rejected("AUDIT_GAP")
            self.entries.append(e)
        return len(self.entries)
