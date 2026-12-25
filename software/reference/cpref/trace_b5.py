"""Deterministic alarm, handover, suppression and reopen trace for CP-B5."""
from .common import plus
from .incidents import Desk, watch_site

T0 = "2027-01-15T00:00:00Z"


def site_silence():
    """Contact ages in seconds on the WAN and on an independent path. The 300 s limit is a placeholder."""
    d = Desk("site-a")
    rows = []
    for minute, wan, other in ((0, 10, 10), (10, 600, 20), (20, 1200, 620), (30, 5, 5)):
        got = watch_site(d, wan, other, 300, plus(T0, minute * 60))
        rows.append({"minute": minute, "wan_age_s": wan, "independent_age_s": other, "answer": got})
    return {"steps": rows, "incidents": [{k: i[k] for k in ("fault_class", "severity", "condition", "state")} for i in d.incidents.values()]}


def run():
    d = Desk("site-a")
    def at(minutes):
        return plus(T0, minutes * 60)
    # 100 repeats in 100 seconds, with one independent fault in the middle.
    for n in range(100):
        first = d.alarm("asset-pump-1", 1, "cooling.low_flow", "SEV2", plus(T0, n))
        if n == 50:
            second = d.alarm("asset-pump-1", 1, "power.phase_loss", "SEV1", plus(T0, n))
    opened = [(i["incident_id"], i["fault_class"], i["occurrences"]) for i in d.incidents.values()]
    d.acknowledge(second, "op-day", at(3))

    steps = [("acknowledge", d.acknowledge(first, "op-day", at(5))),
             ("close_after_acknowledge", d.close(first, "op-day", at(6))),
             ("handover_offer", d.offer_handover(first, "op-day", "op-night", at(30)))]
    steps.append(("owner_before_accept", d.incidents[first]["owner"]))
    steps.append(("handover_accept", d.accept_handover(first, "op-night", at(35))))
    w = d.order("asset-pump-1", 1, "Replace pump coupling", "op-night", first, isolation_required=True)
    steps += [("access_self_approval", d.approve_access(w, "op-night", "human", at(40), at(160))),
              ("access_without_permit", d.approve_access(w, "lead", "human", at(40), at(160))),
              ("access_approved", d.approve_access(w, "lead", "human", at(40), at(160), "permit-ref-1")),
              ("suppress_protection", d.suppress(["asset-pump-1"], ["protection.trip"], at(40), at(160), w, "lead", "op-night")),
              ("suppress_everything", d.suppress(["*"], ["cooling.vibration"], at(40), at(160), w, "lead", "op-night")),
              ("suppress_scoped", d.suppress(["asset-pump-1"], ["cooling.vibration"], at(40), at(160), w, "lead", "op-night")),
              ("start_work", d.start(w, "tech-1", at(45)))]
    held = d.alarm("asset-pump-1", 1, "cooling.vibration", "SEV3", at(60))
    other = d.alarm("asset-pump-2", 1, "cooling.vibration", "SEV3", at(61))
    steps += [("suppressed_alarm_incident", held), ("unscoped_asset_incident", other),
              ("finish_without_evidence", d.finish(w, "tech-1", [], at(100))),
              ("finish", d.finish(w, "tech-1", [{"ref": "photo-1", "digest": "sha256:" + "1" * 64}], at(101))),
              ("verify_by_performer", d.verify(w, "tech-1", True, at(102))),
              ("verify_while_active", d.verify(w, "lead", True, at(103)))]
    d.alarm("asset-pump-1", 1, "cooling.low_flow", "SEV2", at(104), "UNKNOWN")
    steps.append(("verify_while_signal_lost", d.verify(w, "lead", True, at(105))))
    steps.append(("verify_failed", d.verify(w, "lead", False, at(110))))
    state_after_fail = d.incidents[first]["state"]
    expired = d.expire_windows(at(160), {("asset-pump-1", "cooling.vibration")})
    steps += [("access_again", d.approve_access(w, "lead", "human", at(170), at(300), "permit-ref-2")),
              ("restart_work", d.start(w, "tech-2", at(175))),
              ("finish_again", d.finish(w, "tech-2", [{"ref": "photo-2", "digest": "sha256:" + "2" * 64}], at(200)))]
    d.alarm("asset-pump-1", 1, "cooling.low_flow", "SEV2", at(205), "CLEAR")
    steps.append(("verify_passed", d.verify(w, "lead", True, at(210))))
    d.alarm("asset-pump-1", 1, "cooling.low_flow", "SEV2", at(220))
    i = d.incidents[first]
    return {"scenario": "synthetic pump fault with a second independent fault", "opened_by_burst": opened,
            "steps": [list(s) for s in steps], "state_after_failed_verification": state_after_fail,
            "incidents_from_expired_suppression": expired,
            "suppressed_records": len(d.suppressed), "final_state": i["state"], "reopen_count": i["reopen_count"],
            "sla": i["sla"], "timeline": i["timeline"], "site_silence": site_silence(), "breaches_at_9h": [list(b) for b in d.breaches(at(540))],
            "_desk": d}
