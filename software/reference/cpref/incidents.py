"""CP-B5 reference model: alarms, incidents, suppression and work orders.

Acknowledgement changes who is looking. Only verification changes whether it is fixed.
"""
from .common import plus, ts

SLA_S = {"SEV0": (60, 4 * 3600), "SEV1": (300, 4 * 3600), "SEV2": (900, 8 * 3600), "SEV3": (3600, 3 * 86400), "SEV4": (86400, 14 * 86400)}
LIFE_SAFETY = ("fire.", "gas.", "agent.", "refrigerant.", "co.")        # always SEV0, whatever the sender says
NEVER_SUPPRESSED = LIFE_SAFETY + ("protection.", "safeguard.", "leak.", "access.forced", "site.silent", "person.trapped")
MAX_WINDOW_S = 12 * 3600


class Desk:
    def __init__(self, site_id):
        self.site_id = site_id
        self.incidents, self.orders, self.windows, self.suppressed = {}, {}, [], []

    # -- alarms and incidents ------------------------------------------------------
    def alarm(self, asset_id, identity_epoch, fault_class, severity, at, state="ACTIVE", ref=None):
        """state is ACTIVE, CLEAR or UNKNOWN. UNKNOWN means the signal was lost, not that the fault went away."""
        if fault_class.startswith(LIFE_SAFETY):
            severity = "SEV0"
        key = f"{self.site_id}|{asset_id}|{identity_epoch}|{fault_class}"
        i = self._open(key)
        if i:
            i["condition"], i["last_seen"] = state, at
            if state == "ACTIVE":
                i["occurrences"] += 1
                if severity < i["severity"]:        # SEV1 sorts before SEV2
                    self._note(i, at, "system", f"SEVERITY_RAISED {i['severity']}->{severity}")
                    i["severity"] = severity
                    ack, fix = SLA_S[severity]
                    i["sla"] = {"acknowledge_by": min(i["sla"]["acknowledge_by"], plus(at, ack), key=ts),
                                "resolve_by": min(i["sla"]["resolve_by"], plus(at, fix), key=ts)}
                if i["state"] == "RESOLVED":
                    self._reopen(i, at, "system", "CONDITION_RETURNED")
            return i["incident_id"]
        if state != "ACTIVE":
            return None
        if self._window(asset_id, fault_class, at):
            self.suppressed.append({"asset_id": asset_id, "identity_epoch": identity_epoch, "fault_class": fault_class,
                                    "severity": severity, "at": at})
            return None
        return self._create(key, asset_id, identity_epoch, fault_class, severity, at)

    def _create(self, key, asset_id, identity_epoch, fault_class, severity, at):
        iid = f"inc-{len(self.incidents) + 1:04d}"
        ack, fix = SLA_S[severity]
        self.incidents[iid] = {
            "schema": "cp.incident/1.0", "incident_id": iid, "site_id": self.site_id, "asset_id": asset_id,
            "identity_epoch": identity_epoch, "fault_class": fault_class, "dedup_key": key, "severity": severity, "state": "OPEN",
            "condition": "ACTIVE", "opened_at": at, "occurrences": 1, "last_seen": at, "owner": None, "pending_owner": None,
            "sla": {"acknowledge_by": plus(at, ack), "resolve_by": plus(at, fix)}, "reopen_count": 0,
            "timeline": [{"at": at, "actor": "system", "event": "OPENED"}]}
        return iid

    def _open(self, key):
        return next((i for i in self.incidents.values() if i["dedup_key"] == key and i["state"] != "CLOSED"), None)

    @staticmethod
    def _note(i, at, actor, event):
        i["timeline"].append({"at": at, "actor": actor, "event": event})

    def _reopen(self, i, at, actor, why):
        """The SLA clock keeps its original deadline. Reopening never buys time."""
        i["state"], i["reopen_count"] = "OPEN", i["reopen_count"] + 1
        self._note(i, at, actor, f"REOPENED {why}")

    def acknowledge(self, iid, person, at):
        i = self.incidents[iid]
        if i["state"] != "OPEN":
            return "NOT_OPEN"
        i["state"], i["owner"] = "ACKNOWLEDGED", person
        self._note(i, at, person, "ACKNOWLEDGED")
        return "ACKNOWLEDGED"

    def offer_handover(self, iid, owner, to, at):
        i = self.incidents[iid]
        if i["owner"] != owner or to == owner:
            return "NOT_OWNER"
        i["pending_owner"] = to
        self._note(i, at, owner, f"HANDOVER_OFFERED {to}")
        return "OFFERED"

    def accept_handover(self, iid, person, at):
        i = self.incidents[iid]
        if i["pending_owner"] != person:
            return "NOT_OFFERED"
        i["owner"], i["pending_owner"] = person, None
        self._note(i, at, person, "HANDOVER_ACCEPTED")
        return "ACCEPTED"

    def close(self, iid, person, at):
        i = self.incidents[iid]
        if i["state"] != "RESOLVED":
            return "NOT_RESOLVED"
        i["state"] = "CLOSED"
        self._note(i, at, person, "CLOSED")
        return "CLOSED"

    def breaches(self, now):
        out = []
        for i in self.incidents.values():
            if i["state"] == "OPEN" and i["reopen_count"] == 0 and ts(now) > ts(i["sla"]["acknowledge_by"]):
                out.append((i["incident_id"], "ACKNOWLEDGE"))
            if i["state"] not in ("RESOLVED", "CLOSED") and ts(now) > ts(i["sla"]["resolve_by"]):
                out.append((i["incident_id"], "RESOLVE"))
        return out

    # -- maintenance windows ------------------------------------------------------------
    def suppress(self, assets, fault_classes, start, end, work_order_id, approved_by, requested_by):
        if not assets or not fault_classes or "*" in assets or "*" in fault_classes:
            return "SCOPE_TOO_WIDE"
        if any(f.startswith(NEVER_SUPPRESSED) for f in fault_classes):
            return "CLASS_NEVER_SUPPRESSED"
        length = (ts(end) - ts(start)).total_seconds()
        if not 0 < length <= MAX_WINDOW_S:
            return "WINDOW_LENGTH"
        if not approved_by or approved_by == requested_by or work_order_id not in self.orders:
            return "APPROVAL_REQUIRED"
        self.windows.append({"assets": set(assets), "classes": set(fault_classes), "start": start, "end": end, "swept": False})
        return "SUPPRESSED"

    def _window(self, asset_id, fault_class, at):
        return next((w for w in self.windows if asset_id in w["assets"] and fault_class in w["classes"]
                     and ts(w["start"]) <= ts(at) < ts(w["end"])), None)

    def expire_windows(self, now, still_active):
        """still_active holds (asset_id, fault_class) pairs read now. Those raise incidents at once."""
        opened = []
        for w in self.windows:
            if w["swept"] or ts(now) < ts(w["end"]):
                continue
            w["swept"] = True
            for asset_id, fault_class in sorted(still_active):
                held = [s for s in self.suppressed if (s["asset_id"], s["fault_class"]) == (asset_id, fault_class)]
                if asset_id in w["assets"] and fault_class in w["classes"] and held:
                    iid = self.alarm(asset_id, held[-1]["identity_epoch"], fault_class, min(s["severity"] for s in held), now)
                    self._note(self.incidents[iid], now, "system", f"SUPPRESSION_EXPIRED {len(held)} held")
                    opened.append(iid)
        return opened

    # -- work orders ------------------------------------------------------------------------
    def order(self, asset_id, identity_epoch, task, requested_by, incident_id=None, isolation_required=False):
        wid = f"wo-{len(self.orders) + 1:04d}"
        self.orders[wid] = {
            "schema": "cp.workorder/1.0", "work_order_id": wid, "incident_id": incident_id, "asset_id": asset_id,
            "identity_epoch": identity_epoch, "task": task, "requested_by": requested_by,
            "access": {"approved_by": None, "valid_from": None, "valid_to": None},
            "isolation": {"required": isolation_required, "permit_ref": None}, "state": "REQUESTED",
            "performed_by": None, "verified_by": None, "evidence": []}
        return wid

    def approve_access(self, wid, approver, approver_kind, start, end, permit_ref=None):
        o = self.orders[wid]
        if approver_kind != "human" or approver == o["requested_by"]:
            return "APPROVER_NOT_ELIGIBLE"
        if o["state"] not in ("REQUESTED", "VERIFICATION_FAILED"):
            return "WRONG_STATE"
        if o["isolation"]["required"] and not permit_ref:
            return "PERMIT_REQUIRED"
        o["access"] = {"approved_by": approver, "valid_from": start, "valid_to": end}
        o["isolation"]["permit_ref"], o["state"] = permit_ref, "ACCESS_APPROVED"
        return "ACCESS_APPROVED"

    def start(self, wid, person, at):
        o = self.orders[wid]
        if o["state"] != "ACCESS_APPROVED" or not ts(o["access"]["valid_from"]) <= ts(at) < ts(o["access"]["valid_to"]):
            return "ACCESS_NOT_VALID"
        o["state"], o["performed_by"] = "IN_PROGRESS", person
        i = self.incidents.get(o["incident_id"])
        if i:
            i["state"] = "IN_PROGRESS"
            self._note(i, at, person, f"WORK_STARTED {wid}")
        return "IN_PROGRESS"

    def finish(self, wid, person, evidence, at):
        o = self.orders[wid]
        if o["state"] != "IN_PROGRESS" or person != o["performed_by"] or not evidence:
            return "EVIDENCE_REQUIRED" if not evidence else "WRONG_STATE"
        o["state"] = "WORK_DONE"
        o["evidence"] += evidence
        i = self.incidents.get(o["incident_id"])
        if i:
            i["state"] = "AWAITING_VERIFICATION"
            self._note(i, at, person, f"WORK_DONE {wid}")
        return "WORK_DONE"

    def verify(self, wid, person, passed, at):
        o = self.orders[wid]
        if o["state"] != "WORK_DONE":
            return "WRONG_STATE"
        if person == o["performed_by"]:
            return "VERIFIER_NOT_INDEPENDENT"
        i = self.incidents.get(o["incident_id"])
        if passed and i and i["condition"] != "CLEAR":
            return "CONDITION_NOT_CLEAR"            # a person cannot sign off an active or unknown signal
        o["verified_by"] = person
        o["state"] = "VERIFIED" if passed else "VERIFICATION_FAILED"
        if i and passed:
            i["state"] = "RESOLVED"
            self._note(i, at, person, f"VERIFIED {wid}")
        elif i:
            self._reopen(i, at, person, f"VERIFICATION_FAILED {wid}")
        return o["state"]


def watch_site(desk, primary_age_s, independent_age_s, limit_s, now):
    """Fleet-side check of one site. An age of None means that path has never reported.

    Losing both paths is not evidence of a WAN cut. Someone has to go and look.
    """
    primary, independent = [a is not None and a <= limit_s for a in (primary_age_s, independent_age_s)]
    site = desk.site_id
    silent = not primary and not independent
    desk.alarm(site, 1, "site.silent", "SEV1", now, "ACTIVE" if silent else "CLEAR")
    # While the site is silent the state of the WAN alone is unknown, not clear.
    desk.alarm(site, 1, "site.wan_lost", "SEV2", now, "CLEAR" if primary else "UNKNOWN" if silent else "ACTIVE")
    return "ATTEND_IN_PERSON" if silent else "IN_CONTACT" if primary else "WAN_LOST"
