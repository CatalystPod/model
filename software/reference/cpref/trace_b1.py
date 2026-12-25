"""Deterministic 24-hour partition trace for CP-B1. Synthetic data only."""
import copy
import random

from .common import plus
from .sync import CrashInjected, Outbox, Receiver, drain_hours, make_batch, make_message, outbox_size

T0 = "2027-01-15T00:00:00Z"
SITE = "site-a"


def _intent(obj, base, rev, not_after, spec, **target):
    return {"object": obj, "base_rev": base, "rev": rev, "not_after": not_after, "spec": spec, **target}


def run():
    def at(hours):
        return plus(T0, hours * 3600)
    fleet = Receiver(SITE, "site.facts", epoch=1)       # fleet side, receives facts
    site = Receiver(SITE, "fleet.intent", epoch=1)      # site side, receives intent
    facts = Outbox(SITE, "site.facts", epoch=1)
    intents = Outbox(SITE, "fleet.intent", epoch=1)
    site.register_asset("asset-srv-7", 1)

    # Before the partition: one accepted intent, sixty acknowledged facts.
    intents.add(at(-2), "intent.desired_state", _intent("workload-policy", 0, 1, at(72), {"tier": "standard"}))
    r = site.receive(intents.batches(10, "pre")[0], SITE, at(-2))
    intents.ack(r["cursor"])
    for n in range(60):
        facts.add(plus(T0, -3600 + n * 60), "fact.recorded", {"kind": "heartbeat", "n": n})
    facts.ack(fleet.receive(facts.batches(100, "pre")[0], SITE, at(0))["cursor"])

    # Partition, hours 0 to 24. Facts accumulate; nothing is delivered in either direction.
    for minute in range(1440):
        facts.add(plus(T0, minute * 60), "fact.recorded", {"kind": "heartbeat", "n": 60 + minute})
    facts.shed(1201, 1230, at(24), "DISK_PRESSURE_LOW_PRIORITY")   # thirty entries become one declared gap
    site.local_change("maintenance-window", {"start": at(20), "owner": "site"})
    site.register_asset("asset-srv-7", 2)               # server replaced during the partition
    accepted = _intent("workload-policy", 1, 2, at(30), {"tier": "batch-first"})
    intents.add(at(1), "intent.desired_state", accepted)
    intents.add(at(2), "intent.desired_state", _intent("workload-policy", 2, 3, at(6), {"tier": "burst"}))
    intents.add(at(3), "intent.desired_state", _intent("maintenance-window", 0, 1, at(40), {"start": at(30), "owner": "fleet"}))
    intents.add(at(4), "intent.desired_state", _intent("firmware-ring:asset-srv-7", 0, 1, at(48), {"ring": "early"},
                                                       asset_id="asset-srv-7", identity_epoch=1))
    intents.add(at(5), "intent.desired_state", accepted)  # same revision authored twice

    # Reconnect at hour 24: shuffled, every batch sent twice, one crash, one lost acknowledgement.
    now = at(24)
    rng = random.Random(9)
    batches = facts.batches(100, "f")
    order = list(batches) + [copy.deepcopy(b) for b in batches]
    rng.shuffle(order)
    crashes, duplicates, max_missing = 0, 0, 0
    for n, batch in enumerate(order):
        if n == 5:
            fleet.fail_before_commit = True
            try:
                fleet.receive(batch, SITE, now)
            except CrashInjected:
                crashes += 1                           # nothing persisted; the sender retries
            fleet.fail_before_commit = False
        got = fleet.receive(batch, SITE, now)
        duplicates += sum(x["status"] == "DUPLICATE" for x in got["results"])
        max_missing = max(max_missing, sum(b - a + 1 for a, b in got["missing"]))
        if n != 8:                                     # acknowledgement 8 is lost
            facts.ack(got["cursor"])

    pending = [intents.pending[s] for s in sorted(intents.pending)]
    shuffled = pending[::-1]
    site.receive(make_batch(shuffled[:2], 1, "i0"), SITE, now)
    out_of_order_cursor = site.cursor
    final = site.receive(make_batch(shuffled, 1, "i1"), SITE, now)
    replay = site.receive(make_batch(shuffled, 1, "i2"), SITE, now)
    forged = make_message(SITE, "fleet.intent", 1, 2, at(1), "intent.desired_state",
                          _intent("workload-policy", 1, 2, at(30), {"tier": "altered"}))
    reused = site.receive(make_batch([forged], 1, "i3"), SITE, now)
    command = make_message(SITE, "fleet.intent", 1, 7, at(6), "command.issue", {"register": 40001, "value": 1})
    refused = site.receive(make_batch([command], 6, "i4"), SITE, now)

    snap = site.snapshot(now)
    return {
        "scenario": "24-hour partition, synthetic, seed 9",
        "facts": {
            "created": 1500, "shed_and_declared": 30, "delivered_unique": fleet.count("effect", "kind='fact'"),
            "duplicate_messages_received": duplicates, "crashes_before_commit": crashes,
            "peak_missing_while_reordered": max_missing, "final_cursor": fleet.cursor,
            "final_missing": fleet.missing(), "outbox_left": len(facts.pending),
            "gaps": fleet.snapshot(now)["gaps"],
            "duplicate_effects": fleet.db.execute(
                "SELECT COUNT(*) FROM (SELECT k FROM effect GROUP BY kind, k, n HAVING COUNT(*)>1)").fetchone()[0]},
        "intents": {
            "cursor_while_out_of_order": out_of_order_cursor,
            "dispositions": {str(x["seq"]): x["disposition"] for x in sorted(final["results"], key=lambda x: x["seq"])},
            "replay_statuses": sorted({x["status"] for x in replay["results"]}),
            "reused_sequence": reused["results"][0]["code"],
            "command_message": refused["results"][0]["code"],
            "effects": site.count("effect"), "objects": snap["objects"], "quarantine": snap["quarantine"]},
        "sizing": sizing(),
    }


def sizing():
    cases = {"edge": (40, 400, 24 * 14, 10), "standard": (400, 400, 24 * 14, 50), "high_density": (4000, 400, 24 * 14, 200)}
    out = {}
    for name, (rate, size, hours, link) in cases.items():
        s = outbox_size(rate, size, hours, overhead=1.8, reserve=0.3)
        drain = drain_hours(rate, size, 24, link, 0.5)
        out[name] = {"events_per_s": rate, "bytes_per_event": size, "retention_h": hours, "link_mbps": link,
                     "raw_gb": round(s["raw_gb"], 1), "disk_gb": round(s["disk_gb"], 1),
                     "drain_h_after_24h": round(drain, 2) if drain is not None else None}
    return out
