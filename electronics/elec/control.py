"""CP-F5: interpreter and exhaustive checker for the conceptual state table.

A planning model. It is not controller code and carries no safety rating.
"""
import json
from collections import deque
from pathlib import Path

TABLE = Path(__file__).resolve().parents[1] / "data/controller_states.json"


def load(path=TABLE):
    return json.loads(Path(path).read_text())


def initial(tab):
    return {"state": tab["initial"], "latch": False, "trip_active": False, "manual": False, "sensors": "unknown", "host": False}


def step(tab, s, event, actor):
    """Apply one event. Returns (new state, record). An event nobody may send changes nothing."""
    s = dict(s)
    ev = tab["events"].get(event)
    rec = {"event": event, "actor": actor, "from": s["state"]}
    if ev is None or actor not in ev["actors"]:
        return s, {**rec, "to": s["state"], "result": "rejected", "why": "actor_not_authorised"}
    s.update(ev.get("sets", {}))  # physical facts change whatever the state is
    for tr in tab["transitions"]:
        if s["state"] in tr["from"] and event in tr["on"] and all(s[k] == v for k, v in tr.get("when", {}).items()):
            s["state"] = tr["to"]
            s.update(tr.get("sets", {}))
            return s, {**rec, "to": s["state"], "result": "transition", "id": tr["id"]}
    return s, {**rec, "to": s["state"], "result": "no_change"}


def explore(tab):
    """Every reachable state under every event from every actor."""
    start = initial(tab)
    key = lambda s: tuple(sorted(s.items()))
    seen, queue, edges = {key(start): start}, deque([start]), []
    while queue:
        s = queue.popleft()
        for event, ev in tab["events"].items():
            for actor in tab["actors"]:
                n, rec = step(tab, s, event, actor)
                edges.append((s, event, actor, n, rec))
                if key(n) not in seen:
                    seen[key(n)] = n
                    queue.append(n)
    return list(seen.values()), edges


def violations(tab):
    states, edges = explore(tab)
    out = set()
    remote = set(tab["remote_actors"])
    run = set(tab["energised_states"])
    for s, event, actor, n, rec in edges:
        if s["latch"] and not n["latch"] and (actor != "local_operator" or s["trip_active"]):
            out.add(("LATCH_CLEARED_WITHOUT_LOCAL_AUTHORITY", event, actor))
        if actor in remote and s != n:
            out.add(("REMOTE_ACTOR_CHANGED_STATE", event, actor))
        if s["state"] not in run and n["state"] in run and event not in tab["start_events"]:
            out.add(("STARTED_WITHOUT_AUTHORISATION", event, actor))
    for s in states:
        if s["trip_active"] and s["state"] in run:
            out.add(("ENERGISED_WHILE_TRIPPED", s["state"], ""))
        if s["latch"] and s["state"] in run:
            out.add(("ENERGISED_WHILE_LATCHED", s["state"], ""))
        if s["sensors"] == "bad" and s["state"] == "RUN_AUTO":
            out.add(("AUTO_ON_BAD_SENSORS", s["state"], ""))
        if s["state"] not in tab["states"]:
            out.add(("UNKNOWN_STATE", s["state"], ""))
    for name in tab["states"]:
        o = tab["outputs"]
        if o["it_heat_permissive"][name] and name not in run:
            out.add(("IT_HEAT_ALLOWED_WHEN_STOPPED", name, ""))
        if "off" in (o["cooling"][name], o["gas_ventilation"][name]):
            out.add(("COOLING_OR_VENTILATION_SWITCHED_OFF", name, ""))
    unreached = set(tab["states"]) - {s["state"] for s in states}
    out |= {("UNREACHABLE", x, "") for x in unreached}
    used = {rec["id"] for *_, rec in edges if rec["result"] == "transition"}
    out |= {("DEAD_TRANSITION", tr["id"], "") for tr in tab["transitions"] if tr["id"] not in used}
    return sorted(out)


COOLING_RETURN = {"leak_trip_active": False, "pressure_trip_active": False, "loop_normal": True, "guards_closed": True, "locked_off": False,
                  "work_permit_open": False}


def cooling_waits_for(facts):
    """Why pumps and fans may not return by themselves after a power cut. Empty means they may.

    Draft rule for the cooling unit's own local control. A fact that is missing
    counts against a start. IT load is not covered: it always waits for a person.
    """
    return [k for k, need in COOLING_RETURN.items() if facts.get(k) is not need]


def next_epoch(epoch, rec):
    """Command epoch, owned and stored by the controller. Any transition makes older approvals useless."""
    return epoch + (rec["result"] == "transition")


def judge_request(plant, req, now_s, limits, last_sequence, epoch, enabled=False):
    """IF-CTRL-01: the controller's own decision on a request the site broker sent.

    Returns (accepted, reason). Accepting changes one setpoint inside fixed
    limits. It can never change the controller state, a trip or a latch.
    The interface is reserved and disabled in the draft architecture, so
    `enabled` is off unless a reviewed decision turns it on.
    """
    checks = [
        (enabled is True, "interface_disabled"),
        (req.get("actor") == "site_broker", "actor_not_authorised"),
        (req.get("origin") == "person", "origin_not_a_named_person"),
        (req.get("person_on_site") is True, "person_not_on_site"),
        (bool(req.get("approved_by")) and req.get("approved_by") != req.get("proposed_by"), "no_independent_approval"),
        (req.get("epoch") == epoch, "approved_for_earlier_state"),
        (req.get("sequence", -1) > last_sequence, "replayed"),
        (req.get("issued_s", now_s + 1) <= now_s < req.get("expires_s", 0), "expired_or_future"),
        (not plant["manual"], "manual_override_active"),
        (plant["state"] == "RUN_AUTO" and not plant["latch"] and plant["sensors"] == "good", "state_does_not_allow"),
        (req.get("setpoint") in limits, "setpoint_not_writable"),
    ]
    for ok, why in checks:
        if not ok:
            return False, why
    lim = limits[req["setpoint"]]
    if req.get("unit") != lim["unit"]:
        return False, "wrong_unit"
    if not lim["lo"] <= req.get("value", float("nan")) <= lim["hi"]:
        return False, "outside_limits"
    if abs(req["value"] - lim["current"]) > lim["max_step"]:
        return False, "step_too_large"
    return True, "accepted"
