"""CP-H4: join observations to installed identity and to model results. Read only."""
from datetime import timedelta

from . import graph as g

STATES = ("measured", "uncertain", "bad", "missing", "stale", "sensor_replaced", "calibration_expired", "identity_conflict", "not_installed")
MODEL_STATES = ("model_current", "model_stale", "model_uncorrelated", "no_model")


def stream_state(records, position, observations, at, max_age_s, calibration_due=None):
    """One display state for one position at one instant, most serious first.

    `observations` are in the twin's own form, where `source` is a cp:str stream.
    Use `from_platform` on records from issue #24. Values are never invented:
    every state except measured, uncertain and sensor_replaced returns value None.
    """
    now = g.t(at)
    _, edges = g.split(g.current(records))
    ins = next((e for e in edges.values() if e["type"] == "installed_at" and e["to"] == position and g.active(e, at)), None)
    base = {"position": position, "at": at, "value": None, "unit": None, "serial": ins and ins["from"], "event_time": None, "note": ""}
    if ins is None:
        return {**base, "state": "not_installed", "note": "position empty at this time"}
    streams = {e["from"] for e in edges.values() if e["type"] == "observed_at" and e["to"] == position}
    mine = [o for o in observations if o["source"] in streams and g.t(o["event_time"]) <= now and g.t(o["ingest_time"]) <= now]
    if not mine:
        return {**base, "state": "missing", "note": "no observation received"}
    o = max(mine, key=lambda o: (g.t(o["event_time"]), o["sequence"]))
    got = {**base, "event_time": o["event_time"], "unit": o["unit"]}
    fitted_then = g.occupant(records, position, o["event_time"])
    if fitted_then != o["asset"]:
        return {**got, "state": "identity_conflict", "note": f"reported by {o['asset']}, record says {fitted_then}"}
    epochs = {e["identity_epoch"] for e in edges.values() if e["type"] == "assembled_into" and e["to"] == o["asset"] and "identity_epoch" in e and g.active(e, o["event_time"])}
    if epochs and o.get("identity_epoch") is not None and o["identity_epoch"] != max(epochs):
        return {**got, "state": "identity_conflict", "note": f"identity epoch {o['identity_epoch']}, record says {max(epochs)}; a board may have been swapped"}
    if o["asset"] != ins["from"]:
        return {**got, "state": "missing", "note": "last value belongs to the removed sensor"}
    if now - g.t(o["event_time"]) > timedelta(seconds=max_age_s):
        return {**got, "state": "stale", "note": f"older than {max_age_s} s"}
    if o["quality"] == "bad" or o["value"] is None:
        return {**got, "state": "bad", "note": o.get("reason", "")}
    due = (calibration_due or {}).get(o["asset"])
    if due and now >= g.t(due):
        return {**got, "state": "calibration_expired", "note": f"due {due}"}
    got["value"] = o["value"]
    if o["quality"] == "uncertain":
        return {**got, "state": "uncertain", "note": o.get("reason", "")}
    if any(e["type"] == "installed_at" and e["to"] == position and e["from"] != ins["from"] and "valid_to" in e
           and g.t(e["valid_to"]) <= g.t(ins["valid_from"]) for e in edges.values()) and now - g.t(ins["valid_from"]) <= timedelta(days=1):
        return {**got, "state": "sensor_replaced", "note": f"new serial since {ins['valid_from']}; trend is not continuous"}
    return {**got, "state": "measured"}


def from_platform(records, obs):
    """Convert one cp.observation/1.x record (issue #24, draft) to the twin's form.

    installation_id is the installed_at edge without its "e:" prefix (confirmed by
    the platform work, whose registry issues it).
    That edge gives the position, and the position and signal give the stream.
    The reported asset is kept as sent, so a wrong serial still shows as a conflict.
    Raises ValueError when the record cannot be placed; never guesses.
    """
    if not str(obs.get("schema")).startswith("cp.observation/1."):  # minor versions only add optional fields
        raise ValueError("SCHEMA_NOT_SUPPORTED")
    nodes, edges = g.split(g.current(records))
    ins = edges.get("e:" + obs["installation_id"])
    if ins is None or ins["type"] != "installed_at":
        raise ValueError("UNKNOWN_INSTALLATION")
    found = [nodes[e["from"]] for e in edges.values() if e["type"] == "observed_at" and e["to"] == ins["to"] and nodes[e["from"]]["signal"] == obs["signal"]]
    if len(found) != 1:
        raise ValueError("NO_SINGLE_STREAM")
    if obs["unit"] != found[0]["unit"]:
        raise ValueError("UNIT_MISMATCH")
    quality = {"GOOD": "good", "UNCERTAIN": "uncertain", "BAD": "bad"}[obs["quality"]]
    if (quality == "bad") != (obs["value"] is None):
        raise ValueError("VALUE_CONTRADICTS_QUALITY")
    return {"asset": obs["asset_id"], "signal": obs["signal"], "value": obs["value"], "unit": obs["unit"], "event_time": obs["event_time"], "ingest_time": obs["ingest_time"],
            "quality": quality, "reason": ", ".join(obs["reasons"]), "source": found[0]["id"], "sequence": (obs["epoch"], obs["seq"]), "calibration_revision": obs["calibration_rev"],
            "identity_epoch": obs["identity_epoch"]}


def attestation_state(records, test_id):
    """Compare a measured firmware digest with what the graph says was running then.

    The device clock may be wrong by clock_error_s, so every release running
    anywhere in that window is considered. More than one gives "ambiguous".
    """
    nodes, edges = g.split(g.current(records))
    a, at = nodes[test_id]["attestation"], g.t(nodes[test_id]["occurred_at"])
    err = timedelta(seconds=a["clock_error_s"])
    units = {e["to"] for e in edges.values() if e["type"] == "performed_on" and e["from"] == test_id}
    ran = {e["to"] for e in edges.values() if e["type"] == "runs" and e["from"] in units and e.get("slot") == a["slot"]
           and g.t(e["valid_from"]) <= at + err and g.t(e.get("valid_to", g.FAR)) > at - err}
    if not ran:
        return "no_record"
    if a["digest"] not in {nodes[r]["digest"] for r in ran}:
        return "mismatch"
    return "match" if len(ran) == 1 else "ambiguous"


def model_state(records, sim_id, as_of):
    """Stale when the modelled revision is no longer what is specified or installed."""
    nodes, edges = g.split(g.current(records))
    if sim_id not in nodes:
        return {"model": sim_id, "state": "no_model", "note": ""}
    live = [e for e in edges.values() if g.active(e, as_of)]
    targets = [e["to"] for e in edges.values() if e["type"] == "models" and e["from"] == sim_id]
    fitted = {e["from"] for e in live if e["type"] in ("installed_at", "assembled_into")}
    in_use = {e["to"] for e in live if e["type"] in ("specified_by", "runs", "configured_by")} | fitted \
        | {e["to"] for e in live if e["type"] == "instance_of" and e["from"] in fitted}
    old = [x for x in targets if x not in in_use]
    if old:
        return {"model": sim_id, "state": "model_stale", "note": "not in service: " + ", ".join(old)}
    if nodes[sim_id]["correlation"] != "correlated":
        return {"model": sim_id, "state": "model_uncorrelated", "note": "simulated, no physical correlation"}
    return {"model": sim_id, "state": "model_current", "note": ""}


def drift(pairs, limit):
    """Mean difference between a sensor and a reference over good simultaneous pairs."""
    if len(pairs) < 3:
        return {"state": "insufficient_data", "mean": None}
    mean = sum(a - b for a, b in pairs) / len(pairs)
    return {"state": "drift" if abs(mean) > limit else "within_limit", "mean": round(mean, 6)}


def events(records, since, until):
    """Changes ordered by when they were recorded, so a replay is repeatable."""
    out = [{"recorded_at": r["recorded_at"], "record": r["id"], "version": r["version"], "type": r.get("type", r["kind"] if "kind" in r else None),
            "valid_from": r.get("valid_from"), "valid_to": r.get("valid_to")} for r in records if g.t(since) <= g.t(r["recorded_at"]) < g.t(until)]
    return sorted(out, key=lambda e: (g.t(e["recorded_at"]), e["record"], e["version"]))
