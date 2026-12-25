"""CP-H4: join observations to installed identity and to model results. Read only."""
from datetime import timedelta

from . import graph as g

STATES = ("measured", "uncertain", "bad", "missing", "stale", "sensor_replaced", "calibration_expired", "identity_conflict", "not_installed")
MODEL_STATES = ("model_current", "model_stale", "model_uncorrelated", "no_model")


def stream_state(records, position, observations, at, max_age_s, calibration_due=None):
    """One display state for one position at one instant, most serious first.

    `observations` hold the fields named in issue #24, where `source` is taken to
    be a cp:str stream (assumption, to confirm there). Values are never invented:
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
