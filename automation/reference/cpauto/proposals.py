"""CP-G1 reference model: advisory proposals and human decisions.

The most this model can produce is a record that an authorised person agreed.
There is deliberately no function that sends anything to equipment.
"""
from cpref.common import age_s, digest, schema_errors, ts

TERMINAL = {"REJECTED", "EXPIRED", "VETOED", "HUMAN_AUTHORISED"}
CLOCK_SKEW_S = 30


def _times_valid(p) -> bool:
    try:
        for text in [p["created_at"], p["not_after"]] + [e["observed_at"] for e in p["evidence"]]:
            ts(text)
    except ValueError:
        return False
    return True


class Gate:
    def __init__(self, policy: dict, site_id: str):
        self.policy = policy
        self.site_id = site_id
        self.items = {}      # proposal_id -> record
        self.nonces = set()
        self.attempts = []   # (time, author, target) for every submission, accepted or not
        self.audit = []      # hash-chained

    # -- audit ---------------------------------------------------------------
    def _log(self, now, actor, event, proposal_id, codes, state):
        entry = {"n": len(self.audit), "at": now, "actor": actor, "event": event,
                 "proposal_id": proposal_id, "codes": codes, "state": state,
                 "prev": self.audit[-1]["digest"] if self.audit else None}
        entry["digest"] = digest(entry)
        self.audit.append(entry)
        return {"state": state, "codes": codes}

    def audit_intact(self) -> bool:
        prev = None
        for n, entry in enumerate(self.audit):
            if entry["n"] != n or entry["prev"] != prev or entry["digest"] != digest(entry):
                return False
            prev = entry["digest"]
        return True

    # -- submission ----------------------------------------------------------
    def submit(self, ctx: dict, proposal: dict, local: dict, now: str) -> dict:
        """ctx is the authenticated caller, established outside the payload."""
        pid = proposal.get("proposal_id", "unknown")
        target = proposal.get("target")
        target = target.get("asset_id") if isinstance(target, dict) else None
        limited = self._rate_limited(ctx["id"], target, now)
        self.attempts.append((now, ctx["id"], target))
        if limited:
            return self._log(now, ctx["id"], "submit", pid, ["RATE_LIMITED"], "REJECTED")
        if schema_errors("proposal", proposal) or not _times_valid(proposal):
            return self._log(now, ctx["id"], "submit", pid, ["SCHEMA_INVALID"], "REJECTED")
        codes = self._submission_codes(ctx, proposal, local, now)
        if "REPLAYED" in codes:
            # The original record keeps its state. Only the attempt is logged.
            return self._log(now, ctx["id"], "submit", pid, codes, "REJECTED")
        self.nonces.add(proposal["nonce"])
        state = "REJECTED" if codes else "PENDING_APPROVAL"
        self.items[pid] = {"proposal": proposal, "state": state, "approvals": []}
        return self._log(now, ctx["id"], "submit", pid, codes, state)

    def _rate_limited(self, author, target, now) -> bool:
        limits = self.policy["rate_limits"]
        recent = [a for a in self.attempts if age_s(a[0], now) < limits["window_s"]]
        return (sum(a[1] == author for a in recent) >= limits["per_author"]
                or sum(a[2] == target for a in recent) >= limits["per_target"]
                or len(recent) >= limits["per_site"])

    def _submission_codes(self, ctx, p, local, now) -> list:
        codes = []
        if p["nonce"] in self.nonces or p["proposal_id"] in self.items:
            return ["REPLAYED"]
        if p["digest"] != digest(p):
            codes.append("DIGEST_MISMATCH")
        if p["site_id"] != self.site_id or self.site_id not in ctx["sites"]:
            codes.append("SITE_SCOPE")
        if p["author"]["id"] != ctx["id"] or p["author"]["kind"] != ctx["kind"]:
            codes.append("AUTHOR_MISMATCH")
        if p["policy_rev"] != self.policy["policy_rev"]:
            codes.append("POLICY_REVISION")
        cls = self.policy["action_classes"].get(p["action_class"])
        if any(p["action_class"].startswith(x) for x in self.policy["prohibited_prefixes"]):
            codes.append("ACTION_PROHIBITED")
        elif cls is None:
            codes.append("ACTION_UNKNOWN")
        else:
            codes += self._bounds(cls, p, now)
        codes += self._evidence(p, now)
        codes += self._local(p, local, now)
        return codes

    @staticmethod
    def _bounds(cls, p, now) -> list:
        codes = []
        order = ["LOW", "MEDIUM", "HIGH"]
        if order.index(p["risk"]) < order.index(cls["risk_floor"]):
            codes.append("RISK_UNDERSTATED")
        ttl = age_s(p["created_at"], p["not_after"])
        if ttl <= 0 or ttl > cls["max_ttl_s"]:
            codes.append("TTL_OUT_OF_BOUNDS")
        if age_s(now, p["created_at"]) > CLOCK_SKEW_S:
            codes.append("CREATED_IN_FUTURE")
        if ts(now) >= ts(p["not_after"]):
            codes.append("EXPIRED")
        rec, lim = p["recommendation"], cls.get("bounds")
        if lim:
            if rec.get("parameter") != lim["parameter"] or rec.get("unit") != lim["unit"]:
                codes.append("PARAMETER_OR_UNIT")
            elif not (lim["min"] <= rec["proposed"] <= lim["max"]
                      and abs(rec["proposed"] - rec["current"]) <= lim["max_step"] + 1e-9):
                codes.append("OUT_OF_BOUNDS")
        elif "parameter" in rec:
            codes.append("PARAMETER_OR_UNIT")
        return codes

    def _evidence(self, p, now) -> list:
        if not p["evidence"]:
            return ["EVIDENCE_MISSING"]
        codes = set()
        for item in p["evidence"]:
            age = age_s(item["observed_at"], now)
            if age > self.policy["evidence_max_age_s"]:
                codes.add("EVIDENCE_STALE")
            if age < -CLOCK_SKEW_S:
                codes.add("EVIDENCE_FROM_FUTURE")
            if item["quality"] != "GOOD":
                codes.add("EVIDENCE_QUALITY")
        return sorted(codes)

    def _local(self, p, local, now) -> list:
        """Recheck against state read at the site, not state quoted by the author."""
        if local is None:
            return ["LOCAL_STATE_UNAVAILABLE"]
        codes = []
        age = age_s(local["observed_at"], now)
        if (not -CLOCK_SKEW_S <= age <= self.policy["local_state_max_age_s"]
                or local["quality"] != "GOOD"):
            codes.append("LOCAL_STATE_STALE")
        if local["identity_epoch"] != p["target"]["identity_epoch"]:
            codes.append("IDENTITY_CHANGED")
        if local.get("command_epoch") != p["target"].get("command_epoch"):      # missing on one side also refuses
            codes.append("PLANT_STATE_CHANGED")
        if local["manual_override"]:
            codes.append("MANUAL_OVERRIDE_ACTIVE")
        if local["protective_latch"]:
            codes.append("PROTECTIVE_LATCH_ACTIVE")
        if "parameter" in p["recommendation"]:
            cls = self.policy["action_classes"].get(p["action_class"]) or {}
            tol = (cls.get("bounds") or {}).get("state_tolerance", 0)
            if local.get("value") is None or abs(local["value"] - p["recommendation"]["current"]) > tol:
                codes.append("STATE_CHANGED")
        return codes

    # -- human decision ------------------------------------------------------
    def decide(self, ctx: dict, approval: dict, local: dict, now: str) -> dict:
        pid = approval.get("proposal_id", "unknown")
        item = self.items.get(pid)

        def refuse(*codes):
            return self._log(now, ctx["id"], "decide", pid, list(codes), item["state"] if item else "UNKNOWN")

        if schema_errors("approval", approval):
            return refuse("SCHEMA_INVALID")
        if item is None:
            return refuse("NOT_FOUND")
        if ctx["kind"] != "human":
            return refuse("APPROVER_NOT_HUMAN")
        if self.site_id not in ctx["sites"]:
            return refuse("SITE_SCOPE")
        if approval["decision"] == "VETO":
            # Any on-site operator may veto, including after authorisation.
            if not ctx["local_session"] or not set(ctx["roles"]) & set(self.policy["veto_roles"]):
                return refuse("VETO_NOT_LOCAL")
            item["state"] = "VETOED"
            return self._log(now, ctx["id"], "veto", pid, [], "VETOED")
        if item["state"] != "PENDING_APPROVAL":
            return refuse("NOT_PENDING")
        p = item["proposal"]
        cls = self.policy["action_classes"][p["action_class"]]
        if approval["proposal_digest"] != p["digest"]:
            return refuse("APPROVAL_NOT_BOUND")
        if ctx["id"] in (p["author"]["id"], p["author"]["accountable_human"]):
            return refuse("SELF_APPROVAL")
        if not set(ctx["roles"]) & set(cls["approver_roles"]):
            return refuse("ROLE_NOT_PERMITTED")
        if not ctx["local_session"]:
            return refuse("APPROVER_NOT_LOCAL")
        if approval["decision"] == "REJECT":
            item["state"] = "REJECTED"
            return self._log(now, ctx["id"], "decide", pid, ["HUMAN_REJECTED"], "REJECTED")
        if ts(now) >= ts(p["not_after"]):
            item["state"] = "EXPIRED"
            return self._log(now, ctx["id"], "decide", pid, ["EXPIRED"], "EXPIRED")
        if ctx["id"] in item["approvals"]:
            return refuse("DUPLICATE_APPROVER")
        codes = self._evidence(p, now) + self._local(p, local, now)
        if codes:
            item["state"] = "REJECTED"
            return self._log(now, ctx["id"], "recheck", pid, codes, "REJECTED")
        item["approvals"].append(ctx["id"])
        if len(item["approvals"]) < cls["approvals"]:
            return self._log(now, ctx["id"], "decide", pid, ["MORE_APPROVALS_REQUIRED"], "PENDING_APPROVAL")
        item["state"] = "HUMAN_AUTHORISED"
        return self._log(now, ctx["id"], "decide", pid, [], "HUMAN_AUTHORISED")

    def expire(self, now: str) -> list:
        done = []
        for pid, item in self.items.items():
            if item["state"] == "PENDING_APPROVAL" and ts(now) >= ts(item["proposal"]["not_after"]):
                item["state"] = "EXPIRED"
                self._log(now, "system", "expire", pid, ["EXPIRED"], "EXPIRED")
                done.append(pid)
        return done

    def handoff(self, pid: str, now: str) -> dict:
        """What a person takes to the plant's own interface. Not a command."""
        item = self.items[pid]
        valid = item["state"] == "HUMAN_AUTHORISED" and ts(now) < ts(item["proposal"]["not_after"])
        return {"proposal_id": pid, "valid": valid, "approved_by": list(item["approvals"]) if valid else [],
                "not_after": item["proposal"]["not_after"],
                "execution": "HUMAN_AT_PLANT_INTERFACE" if valid else "NONE", "command": None}


def tool_manifest_violations(manifest: dict) -> list:
    """An agent tool may read or draft. Anything else is a violation."""
    bad = []
    for tool in manifest["tools"]:
        if tool.get("effect") not in ("read", "draft"):
            bad.append(f"{tool['name']}: effect {tool.get('effect')!r}")
        for scope in tool.get("credential_scopes", ["<undeclared>"]):
            if not scope.startswith(("read:", "draft:")):
                bad.append(f"{tool['name']}: scope {scope}")
        if tool.get("network_zone") not in ("Z3-site-management", "Z6-fleet"):
            bad.append(f"{tool['name']}: zone {tool.get('network_zone')!r}")
    return bad
