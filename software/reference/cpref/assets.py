"""CP-B2 reference model: enrolment, replacement and credential lifecycle.

Identity belongs to a unit, never to a rack address. An address only has
installation intervals.
"""
from .common import schema_errors, ts

BOARD_ROLES = {"mainboard", "bmc", "controller_board"}


class Registry:
    def __init__(self, site_id):
        self.site_id = site_id
        self.assets, self.expected, self.telemetry = {}, {}, []
        self.requests = {}
        self._n = {"asset": 0, "inst": 0, "cred": 0}

    def _id(self, kind):
        self._n[kind] += 1
        return f"{kind}-{self._n[kind]:04d}"

    def expect(self, manufacturer, serial, part_number, part_revision):
        """Purchase or factory record, entered before the unit arrives."""
        self.expected[(manufacturer, serial)] = (part_number, part_revision)

    # -- lookups ---------------------------------------------------------------
    def by_serial(self, manufacturer, serial):
        return next((a for a in self.assets.values() if (a["manufacturer"], a["serial"]) == (manufacturer, serial)), None)

    def by_key(self, key):
        return next((a for a in self.assets.values() if key and key in a["_keys"]), None)

    def occupant(self, location):
        return next((a for a in self.assets.values()
                     if a["installations"] and a["installations"][-1]["location"] == location
                     and a["installations"][-1]["to"] is None), None)

    # -- POST /enrollments -------------------------------------------------------
    def enroll(self, req):
        """Return one deterministic status. The checks run in a fixed order."""
        if schema_errors("enrollment", req):
            return self._out(req, "SCHEMA_INVALID", None)
        if req["site_id"] != self.site_id:
            return self._out(req, "SITE_SCOPE", None)
        if req["request_id"] in self.requests:
            old_req, old = self.requests[req["request_id"]]
            return old if old_req == req else self._out(req, "REQUEST_ID_REUSED", None)
        result = self._classify(req)
        self.requests[req["request_id"]] = (req, result)
        return result

    def _classify(self, req):
        known, key = self.by_serial(req["manufacturer"], req["serial"]), req.get("identity_key")
        key_owner = self.by_key(key)
        if known and (known["state"] == "RETIRED" or known["trust"] == "REVOKED"):
            return self._out(req, "IDENTITY_REVOKED", known)
        if key_owner and (key_owner["state"] == "RETIRED" or key_owner["trust"] == "REVOKED"):
            return self._out(req, "IDENTITY_REVOKED", key_owner)
        if req.get("attestation") == "FAILED":
            return self._out(req, "ATTESTATION_FAILED", known)
        if key_owner and key_owner is not known:
            return self._out(req, "KEY_BOUND_TO_OTHER_SERIAL", key_owner)
        if known is None:
            return self._new_unit(req)
        return self._known_unit(req, known, key)

    def _new_unit(self, req):
        if (req["manufacturer"], req["serial"]) not in self.expected:
            return self._out(req, "PENDING_REVIEW_UNEXPECTED", None)
        if self.expected[(req["manufacturer"], req["serial"])] != (req["part_number"], req["part_revision"]):
            return self._out(req, "PART_MISMATCH", None)
        prior = self.occupant(req["location"])
        if prior and not req.get("work_order"):
            return self._out(req, "LOCATION_OCCUPIED", prior)
        if prior:
            self.remove(prior["asset_id"], req["observed_at"], req["work_order"])
        a = {"schema": "cp.asset/1.0", "asset_id": self._id("asset"), "site_id": self.site_id, "kind": req["kind"],
             "manufacturer": req["manufacturer"], "model": req["model"], "serial": req["serial"],
             "part_number": req["part_number"], "part_revision": req["part_revision"],
             "identity_key": req.get("identity_key"), "_keys": [req["identity_key"]] if req.get("identity_key") else [],
             "identity_epoch": 1, "state": "ENROLLED_UNTESTED",
             "trust": "ATTESTED" if req.get("attestation") == "VERIFIED" else "RECORD_ONLY",
             "test_status": "NONE", "installations": [], "credentials": [], "components": req["components"], "history": []}
        self.assets[a["asset_id"]] = a
        self._install(a, req["location"], req["observed_at"])
        self._issue(a)
        return self._out(req, "REPLACEMENT_ENROLLED" if prior else "ENROLLED", a)

    def _known_unit(self, req, a, key):
        def boards(parts):
            return {(c["role"], c["serial"]) for c in parts if c["role"] in BOARD_ROLES}
        if a["trust"] == "HELD":
            return self._out(req, "HELD_PENDING_REVIEW", a)
        same_boards = boards(req["components"]) == boards(a["components"])
        same_key = key == a["identity_key"]
        if same_key and same_boards:
            current = a["installations"][-1]
            if current["location"] == req["location"] and current["to"] is None:
                return self._out(req, "ALREADY_ENROLLED", a)
            blocker = self.occupant(req["location"])
            if blocker and blocker is not a:
                return self._out(req, "LOCATION_OCCUPIED", blocker)
            if not req.get("work_order"):
                return self._hold(req, a, "MOVED_WITHOUT_WORK_ORDER")
            self._install(a, req["location"], req["observed_at"])
            a["state"], a["test_status"] = "ENROLLED_UNTESTED", "VOID"
            if not any(c["state"] == "ACTIVE" for c in a["credentials"]):
                self._issue(a)      # returning from removal; the revoked credential stays revoked
            return self._out(req, "MOVED_RETEST_REQUIRED", a)
        if same_boards or not req.get("work_order"):
            # Same serial with another key, or a board change nobody recorded: possible clone.
            return self._hold(req, a, "DUPLICATE_SERIAL_HELD" if not same_key else "BOARD_CHANGED_WITHOUT_WORK_ORDER")
        a["identity_epoch"] += 1
        for c in a["credentials"]:
            c["state"] = "REVOKED"
        a["identity_key"], a["components"] = key, req["components"]
        if key:
            a["_keys"].append(key)
        a["trust"] = "ATTESTED" if req.get("attestation") == "VERIFIED" else "RECORD_ONLY"
        a["state"], a["test_status"] = "ENROLLED_UNTESTED", "VOID"
        self._issue(a)
        return self._out(req, "BOARD_REPLACED_NEW_EPOCH", a)

    def _hold(self, req, a, status):
        a["state"], a["trust"] = "HELD", "HELD"
        return self._out(req, status, a)

    @staticmethod
    def _out(req, status, asset):
        ok = {"ENROLLED", "REPLACEMENT_ENROLLED", "ALREADY_ENROLLED", "MOVED_RETEST_REQUIRED", "BOARD_REPLACED_NEW_EPOCH"}
        if asset is not None:
            asset["history"].append({"at": req.get("observed_at"), "event": status, "request_id": req.get("request_id")})
        return {"request_id": req.get("request_id"), "status": status, "accepted": status in ok,
                "asset_id": asset["asset_id"] if asset else None,
                "identity_epoch": asset["identity_epoch"] if asset else None}

    def release_hold(self, asset_id, reviewer_kind, evidence):
        """A person clears a hold. The unit returns untested with a new credential."""
        a = self.assets[asset_id]
        if reviewer_kind != "human" or not evidence or a["trust"] != "HELD":
            return "RELEASE_REFUSED"
        for c in a["credentials"]:
            c["state"] = "REVOKED"
        a["state"], a["trust"], a["test_status"] = "ENROLLED_UNTESTED", "RECORD_ONLY", "VOID"
        self._issue(a)
        a["history"].append({"at": None, "event": "HOLD_RELEASED", "evidence": evidence})
        return "RELEASED"

    # -- installation and retirement ---------------------------------------------
    def _install(self, a, location, at):
        if a["installations"] and a["installations"][-1]["to"] is None:
            a["installations"][-1]["to"] = at
        a["installations"].append({"installation_id": self._id("inst"), "location": location, "from": at, "to": None})

    def remove(self, asset_id, at, work_order):
        a = self.assets[asset_id]
        a["installations"][-1]["to"] = a["installations"][-1]["to"] or at
        a["state"], a["test_status"] = "REMOVED", "VOID"
        for c in a["credentials"]:
            c["state"] = "REVOKED"
        a["history"].append({"at": at, "event": "REMOVED", "work_order": work_order})

    def retire(self, asset_id, at, work_order):
        self.remove(asset_id, at, work_order)
        a = self.assets[asset_id]
        a["state"], a["trust"] = "RETIRED", "REVOKED"
        a["history"].append({"at": at, "event": "RETIRED", "work_order": work_order})

    def pass_test(self, asset_id, identity_epoch, installation_id, evidence):
        """A test result names the epoch and installation it covered, so it cannot transfer."""
        a = self.assets[asset_id]
        if (a["state"] != "ENROLLED_UNTESTED" or identity_epoch != a["identity_epoch"] or not evidence
                or installation_id != a["installations"][-1]["installation_id"]):
            return "TEST_NOT_APPLICABLE"
        a["state"], a["test_status"] = "IN_SERVICE", "PASSED"
        return "IN_SERVICE"

    # -- credentials ---------------------------------------------------------------
    def _issue(self, a):
        c = {"credential_id": self._id("cred"), "identity_epoch": a["identity_epoch"], "state": "ACTIVE"}
        a["credentials"].append(c)
        return c

    def rotate(self, asset_id):
        a = self.assets[asset_id]
        if a["trust"] in ("HELD", "REVOKED") or a["state"] in ("REMOVED", "RETIRED"):
            return "ROTATION_REFUSED"
        if any(c["state"] == "ROTATING_OUT" for c in a["credentials"]):
            return "ROTATION_IN_PROGRESS"
        for c in a["credentials"]:
            if c["state"] == "ACTIVE":
                c["state"] = "ROTATING_OUT"
        self._issue(a)
        return "ROTATING"

    def finish_rotation(self, asset_id):
        for c in self.assets[asset_id]["credentials"]:
            if c["state"] == "ROTATING_OUT":
                c["state"] = "REVOKED"

    def authenticate(self, credential_id):
        for a in self.assets.values():
            for c in a["credentials"]:
                if c["credential_id"] == credential_id:
                    ok = (c["state"] in ("ACTIVE", "ROTATING_OUT") and c["identity_epoch"] == a["identity_epoch"]
                          and a["trust"] not in ("HELD", "REVOKED"))
                    return a["asset_id"] if ok else None
        return None

    # -- telemetry attribution --------------------------------------------------------
    def record(self, location, event_time, value):
        """Attribute by event time. A late sample belongs to the unit installed then."""
        for a in self.assets.values():
            for i in a["installations"]:
                if i["location"] == location and ts(i["from"]) <= ts(event_time) and (
                        i["to"] is None or ts(event_time) < ts(i["to"])):
                    self.telemetry.append({"asset_id": a["asset_id"], "serial": a["serial"],
                                           "installation_id": i["installation_id"], "event_time": event_time, "value": value})
                    return a["asset_id"]
        return None

    def view(self, asset_id):
        return {k: v for k, v in self.assets[asset_id].items() if not k.startswith("_")}


def reconcile(registry, dcim_devices):
    """Differences for a person to resolve. Neither side is overwritten."""
    diffs, seen = [], set()
    for d in dcim_devices:
        a = registry.by_serial(d["manufacturer"], d["serial"]) if d.get("serial") else None
        if a is None:
            diffs.append((d.get("serial") or d["name"], "ONLY_IN_DCIM"))
            continue
        if a["asset_id"] in seen:
            diffs.append((d["serial"], "DUPLICATE_IN_DCIM"))
        seen.add(a["asset_id"])
        here = a["installations"][-1]
        if d["status"] == "active" and here["to"] is not None:
            diffs.append((d["serial"], "DCIM_ACTIVE_BUT_REMOVED"))
        elif here["to"] is None and here["location"] != d["location"]:
            diffs.append((d["serial"], "LOCATION_DIFFERS"))
    for a in registry.assets.values():
        if a["asset_id"] not in seen and a["state"] not in ("REMOVED", "RETIRED"):
            diffs.append((a["serial"], "ONLY_IN_REGISTRY"))
    return sorted(diffs)
