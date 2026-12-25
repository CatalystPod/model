"""CP-B3 reference model: read-only mapping, ingest quality and energy balance."""
import math
import struct

from .common import age_s, plus, schema_errors, ts

FUTURE_TOLERANCE_S = 5
READ_ONLY = {
    "REDFISH": {"GET", "HEAD"},
    "OPC_UA": {"Read", "Browse", "BrowseNext", "CreateSubscription", "CreateMonitoredItems", "Publish"},
    "MODBUS": {1, 2, 3, 4},
}


def operation_allowed(protocol, operation) -> bool:
    return operation in READ_ONLY.get(protocol, set())


# -- protocol mapping ------------------------------------------------------------
def from_redfish(sensor, point, base, ingest_time):
    """Sensor.ReadingTime is the measurement time. Without it, ingest time is only an upper bound."""
    reasons = []
    health = (sensor.get("Status") or {}).get("State")
    if sensor.get("Reading") is None or health not in (None, "Enabled"):
        return _obs(base, point, None, ingest_time, ingest_time, "BAD", ["NO_READING"], "REDFISH", sensor.get("Reading"))
    if sensor.get("ReadingUnits") != point["unit"]:
        return _obs(base, point, None, ingest_time, ingest_time, "BAD", ["UNIT_MISMATCH"], "REDFISH", sensor["Reading"])
    if not sensor.get("ReadingTime"):
        reasons.append("EVENT_TIME_ESTIMATED")
    return _obs(base, point, sensor["Reading"], sensor.get("ReadingTime") or ingest_time, ingest_time,
                "UNCERTAIN" if reasons else "GOOD", reasons, "REDFISH")


def from_opcua(data_value, point, base, ingest_time):
    """Severity is the top two bits of the StatusCode: 00 good, 01 uncertain, 10 bad."""
    severity = (data_value["StatusCode"] >> 30) & 0b11
    when = data_value.get("SourceTimestamp")
    if severity >= 2 or data_value.get("Value") is None:
        return _obs(base, point, None, when or ingest_time, ingest_time, "BAD", ["SOURCE_BAD"], "OPC_UA")
    reasons = (["SOURCE_UNCERTAIN"] if severity == 1 else []) + ([] if when else ["EVENT_TIME_ESTIMATED"])
    return _obs(base, point, data_value["Value"], when or data_value.get("ServerTimestamp") or ingest_time, ingest_time,
                "UNCERTAIN" if reasons else "GOOD", reasons, "OPC_UA")


def from_modbus(registers, point, base, ingest_time):
    """Modbus carries no unit, time or quality. All three come from the reviewed mapping."""
    if registers is None:
        return _obs(base, point, None, ingest_time, ingest_time, "BAD", ["BUS_TIMEOUT"], "MODBUS")
    words = registers if point["word_order"] == "big" else registers[::-1]
    raw = b"".join(struct.pack(">H", w) for w in words)
    fmt = {"uint16": ">H", "int16": ">h", "uint32": ">I", "int32": ">i", "float32": ">f"}[point["type"]]
    if len(raw) != struct.calcsize(fmt):
        return _obs(base, point, None, ingest_time, ingest_time, "BAD", ["REGISTER_COUNT"], "MODBUS")
    number = struct.unpack(fmt, raw)[0]
    if not math.isfinite(number) or number in point.get("invalid", []):
        return _obs(base, point, None, ingest_time, ingest_time, "BAD", ["NO_READING"], "MODBUS")
    return _obs(base, point, number * point["scale"], ingest_time, ingest_time, "GOOD", [], "MODBUS")


def _obs(base, point, value, event_time, ingest_time, quality, reasons, protocol, raw=None):
    lo, hi = point.get("range", (-math.inf, math.inf))
    if value is not None and not lo <= value <= hi:
        value, raw, quality, reasons = None, value, "BAD", reasons + ["OUT_OF_RANGE"]
    out = {**{k: v for k, v in base.items() if k != "gateway_id"}, "schema": "cp.observation/1.0", "signal": point["signal"], "kind": point["kind"],
           "unit": point["unit"], "value": value, "event_time": event_time, "ingest_time": ingest_time, "quality": quality,
           "reasons": reasons, "calibration_rev": point.get("calibration_rev"),
           "source": {"protocol": protocol, "gateway_id": base["gateway_id"], "point": point["point"], "mapping_rev": point["mapping_rev"]}}
    if raw is not None:
        out["raw_value"] = raw
    return out


# -- ingest ------------------------------------------------------------------------
class Ingest:
    def __init__(self, units):
        self.units = units          # (asset_id, signal) -> registered unit
        self.seen, self.last, self.stored = {}, {}, []

    def accept(self, o):
        if schema_errors("observation", o):
            return "SCHEMA_INVALID"
        stream = (o["site_id"], o["source"]["gateway_id"], o["epoch"])
        key = stream + (o["seq"],)
        if key in self.seen:
            return "DUPLICATE" if self.seen[key] == o else "SEQUENCE_REUSED"
        self.seen[key] = dict(o)
        o = dict(o, reasons=list(o["reasons"]))
        signal = (o["asset_id"], o["signal"])
        if self.units.get(signal) != o["unit"]:
            # Never convert on arrival. A wrong unit means the mapping is wrong.
            o.update(raw_value=o["value"], value=None, quality="BAD", reasons=o["reasons"] + ["UNIT_MISMATCH"])
        clock = []
        if age_s(o["ingest_time"], o["event_time"]) > FUTURE_TOLERANCE_S:
            clock.append("CLOCK_AHEAD")
        prev = self.last.get(signal)
        if prev and prev["epoch"] == o["epoch"] and o["seq"] > prev["seq"] and ts(o["event_time"]) < ts(prev["event_time"]):
            clock.append("CLOCK_BACKWARD")
        if clock:
            o["reasons"] += clock
            if o["quality"] == "GOOD":
                o["quality"] = "UNCERTAIN"
        elif not prev or ts(o["event_time"]) >= ts(prev["event_time"]):
            self.last[signal] = o
        self.stored.append(o)
        return "STORED_" + o["quality"]

    def series(self, asset_id, signal):
        rows = [o for o in self.stored if (o["asset_id"], o["signal"]) == (asset_id, signal)
                and not {"CLOCK_AHEAD", "CLOCK_BACKWARD"} & set(o["reasons"])]
        return sorted(rows, key=lambda o: ts(o["event_time"]))


# -- counters ------------------------------------------------------------------------
def hourly_energy(rows, hour, max_kw, period_s, rollover_kwh=None):
    """Energy in one clock hour from a cumulative counter.

    Returns a value only when the hour is bounded by good samples. A lost interval
    inside the hour is bridged by the counter. A reset is a lower bound, not a value.
    """
    end = plus(hour, 3600)
    good = [o for o in rows if o["quality"] == "GOOD" and 0 <= age_s(hour, o["event_time"]) <= 3600]
    expected = int(3600 / period_s) + 1
    out = {"hour": hour, "kwh": None, "lower_bound_kwh": None, "status": "UNKNOWN", "flags": [],
           "coverage": round(min(1.0, len({o["event_time"] for o in good}) / expected), 3)}
    if len(good) < 2:
        out["flags"].append("INSUFFICIENT_SAMPLES")
        return out
    if age_s(hour, good[0]["event_time"]) > 1 or age_s(good[-1]["event_time"], end) > 1:
        out["flags"].append("BOUNDARY_SAMPLE_MISSING")
    total, certain = 0.0, True
    for a, b in zip(good, good[1:]):
        dt_h = age_s(a["event_time"], b["event_time"]) / 3600
        if dt_h == 0:
            continue
        ceiling = max_kw * dt_h * 1.05
        delta = b["value"] - a["value"]
        if a["installation_id"] != b["installation_id"] or a["identity_epoch"] != b["identity_epoch"]:
            out["flags"].append("METER_REPLACED")
            certain = False
            continue
        if delta < 0 and rollover_kwh and 0 <= delta + rollover_kwh <= ceiling:
            out["flags"].append("ROLLOVER")
            delta += rollover_kwh
        elif delta < 0:
            out["flags"].append("COUNTER_RESET")
            certain = False
            delta = b["value"] if b["value"] <= ceiling else 0.0
        elif delta > ceiling:
            out["flags"].append("IMPLAUSIBLE_STEP")
            certain = False
            delta = 0.0
        if dt_h * 3600 > 1.5 * period_s:
            out["flags"].append("GAP_BRIDGED")
        total += delta
    out["flags"] = sorted(set(out["flags"]))
    out["lower_bound_kwh"] = round(total, 6)
    if certain and "BOUNDARY_SAMPLE_MISSING" not in out["flags"]:
        out["kwh"], out["status"] = round(total, 6), "COMPLETE"
    else:
        out["status"] = "LOWER_BOUND_ONLY"
    return out


# -- nested meters ---------------------------------------------------------------------
def balance(meters, energy, root):
    """Check every parent against its children. Only the root counts as site energy."""
    nodes, complete = [], True
    children = {}
    for name, m in meters.items():
        if m["parent"]:
            children.setdefault(m["parent"], []).append(name)
    for parent in sorted(children):
        names = [parent] + sorted(children[parent])
        if any(energy[n] is None for n in names):
            nodes.append({"node": parent, "status": "UNKNOWN", "missing": [n for n in names if energy[n] is None]})
            complete = False
            continue
        kids = sum(energy[n] for n in children[parent])
        loss = meters[parent].get("expected_loss_kwh", 0.0)
        residual = energy[parent] - kids - loss
        # Worst case linear sum: correlated meter errors cannot be excluded without calibration evidence.
        tol = sum(energy[n] * meters[n]["accuracy"] for n in names) + meters[parent].get("loss_tolerance_kwh", 0.0)
        nodes.append({"node": parent, "metered_kwh": energy[parent], "children_kwh": round(kids, 3), "expected_loss_kwh": loss,
                      "residual_kwh": round(residual, 3), "tolerance_kwh": round(tol, 3),
                      "status": "BALANCED" if abs(residual) <= tol else "IMBALANCE"})
    it = [n for n, m in meters.items() if m.get("it_boundary")]
    ready = complete and all(n["status"] == "BALANCED" for n in nodes) and energy[root] and all(energy[n] for n in it)
    it_kwh = sum(energy[n] for n in it) if ready else None
    return {"nodes": nodes, "site_kwh": energy[root], "it_kwh": round(it_kwh, 3) if it_kwh else None,
            "hourly_energy_ratio": round(energy[root] / it_kwh, 4) if it_kwh else None}


def close_hour(previous, computed, age_after_end_h, final_after_h=48):
    """Late data creates a new revision. A published revision is never edited."""
    revision = (previous or {}).get("revision", 0)
    if previous and {k: previous[k] for k in computed} == computed:
        revision -= 1
    return {**computed, "revision": revision + 1,
            "stage": "FINAL" if age_after_end_h >= final_after_h else "PROVISIONAL"}


def storage_gb_per_day(points, period_s, bytes_per_sample):
    return points * 86400 / period_s * bytes_per_sample / 1e9
