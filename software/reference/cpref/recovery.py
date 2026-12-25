"""CP-B6 reference model: restore order, cloud independence, release and broker walks."""
from graphlib import CycleError, TopologicalSorter


def index(catalog):
    return {s["name"]: s for s in catalog["services"]}


def closure(services, name):
    seen, stack = set(), [name]
    while stack:
        for dep in services[stack.pop()]["depends_on"]:
            if dep not in seen:
                seen.add(dep)
                stack.append(dep)
    return seen


def violations(catalog):
    services, bad = index(catalog), []
    for s in services.values():
        for dep in s["depends_on"] + s.get("degrades_without", []):
            if dep not in services:
                bad.append(f"{s['name']}: unknown dependency {dep}")
    if bad:
        return bad
    try:
        TopologicalSorter({n: s["depends_on"] for n, s in services.items()}).prepare()
    except CycleError as e:
        return [f"cycle: {' -> '.join(e.args[1])}"]
    for name, s in services.items():
        if not s["essential"]:
            continue
        for dep in sorted(closure(services, name)):
            if services[dep]["location"] == "EXTERNAL":
                bad.append(f"{name}: essential service needs external {dep}")
            elif not services[dep]["essential"]:
                bad.append(f"{name}: essential service needs non-essential {dep}")
        if s["location"] == "EXTERNAL":
            bad.append(f"{name}: essential service is external")
    return bad


def restore_plan(catalog):
    """Essential services first. One person works serially; the critical path is the floor for any team."""
    services = {n: s for n, s in index(catalog).items() if s["location"] == "SITE"}
    order, done = [], set()
    while len(order) < len(services):
        ready = [n for n, s in services.items() if n not in done and all(d in done for d in s["depends_on"] if d in services)]
        pick = sorted(ready, key=lambda n: (not services[n]["essential"], list(services).index(n)))[0]
        order.append(pick)
        done.add(pick)
    finish, clock, rows = {}, 0, []
    for n in order:
        finish[n] = max((finish[d] for d in services[n]["depends_on"] if d in finish), default=0) + services[n]["restore_min"]
        clock += services[n]["restore_min"]
        rows.append({"service": n, "essential": services[n]["essential"], "serial_done_min": clock, "earliest_done_min": finish[n]})
    ess = [r for r in rows if r["essential"]]
    return {"order": rows, "essential_serial_min": max(r["serial_done_min"] for r in ess),
            "essential_critical_path_min": max(r["earliest_done_min"] for r in ess)}


def release(current, candidate, healthy_after_s, deadline_s=120):
    """One release on one host. The old version stays installed until the new one proves healthy."""
    log = []
    if not candidate["signature_valid"]:
        return current, ["SIGNATURE_REFUSED"]
    if not candidate["reads_schema"][0] <= current["schema"] <= candidate["reads_schema"][1]:
        return current, ["SCHEMA_INCOMPATIBLE"]
    if not current["reads_schema"][0] <= candidate["schema"] <= current["reads_schema"][1]:
        # Without this, rolling back would leave the old version facing a schema it cannot read.
        return current, ["ROLLBACK_IMPOSSIBLE"]
    log += ["BACKUP_TAKEN", "MIGRATION_EXPANDED", "STARTED"]
    if healthy_after_s is None or healthy_after_s > deadline_s:
        rolled_back = dict(current, schema=candidate["schema"])
        return rolled_back, log + ["HEALTH_DEADLINE_MISSED", "ROLLED_BACK"]
    return candidate, log + ["HEALTHY", "COMMITTED"]


def broker_loss(events, broker_lost_after, unsynced, clear_on):
    """Publish events, then lose a broker that had acknowledged but not flushed its last few.

    clear_on is 'broker' or 'receiver': whose acknowledgement lets the outbox forget an event.
    """
    outbox, broker, received = list(range(events)), [], set()
    for e in range(broker_lost_after):
        broker.append(e)
        if clear_on == "broker":
            outbox.remove(e)
    survived = broker[:len(broker) - unsynced]
    received.update(survived)
    if clear_on == "receiver":
        outbox = [e for e in outbox if e not in received]
    received.update(outbox)          # broker rebuilt empty; the outbox is replayed
    return {"clear_on": clear_on, "delivered": len(received), "lost": sorted(set(range(events)) - received)}
