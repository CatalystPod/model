"""CP-F4: rules that decide whether a board may be released. Synthetic data only."""
from datetime import datetime

ORDER = ["incoming", "program", "functional"]


def when(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def accept_limits(lo, hi, u95):
    """Guard-banded limits: the measurement must pass even if off by its own uncertainty."""
    if hi - lo <= 2 * u95:
        raise ValueError("fixture cannot decide this limit")
    return lo + u95, hi - u95


def release_blocks(board, fixtures, limits, registry):
    """Return every reason the board may not ship. Empty means a person may review it for release."""
    out = []
    last_rework = max([when(r["at"]) for r in board["records"] if r["step"] == "rework"], default=None)
    for r in board["records"]:
        if r["step"] == "rework" and not r.get("authorised_by"):
            out.append("REWORK_NOT_AUTHORISED")
    if sum(r["step"] == "rework" for r in board["records"]) > limits["max_rework"]:
        out.append("REWORK_LIMIT")
    for step in ORDER:
        rs = [r for r in board["records"] if r["step"] == step]
        if not rs:
            out.append(f"MISSING_{step.upper()}")
            continue
        r = max(rs, key=lambda r: when(r["at"]))
        if last_rework and step != "incoming" and when(r["at"]) <= last_rework:
            out.append(f"NOT_REPEATED_AFTER_REWORK_{step.upper()}")
        if step != "functional":
            if r["result"] != "pass":
                out.append(f"FAILED_{step.upper()}")
            continue
        f = fixtures.get(r["fixture"])
        if f is None:
            out.append("UNKNOWN_FIXTURE")
            continue
        if when(r["at"]) >= when(f["calibration_due"]):
            out.append("FIXTURE_CALIBRATION_EXPIRED")
        g = [x for x in f["golden_checks"] if when(x["at"]) <= when(r["at"])]
        newest = max(g, key=lambda x: when(x["at"])) if g else None
        # A known-bad board must fail too; otherwise a fixture stuck on "pass" looks healthy.
        if newest is None or not (newest["good_board_passed"] and newest["bad_board_failed"]) or (when(r["at"]) - when(newest["at"])).total_seconds() > 86400:
            out.append("FIXTURE_NOT_PROVEN")
        for name, lim in limits["measurements"].items():
            m = r["measurements"].get(name)
            if m is None or m.get("unit") != lim["unit"]:
                out.append(f"MEASUREMENT_INVALID_{name}")
                continue
            lo, hi = accept_limits(lim["lo"], lim["hi"], f["u95"][name])
            if not lo <= m["value"] <= hi:
                out.append(f"OUT_OF_LIMITS_{name}")
    prog = [r for r in board["records"] if r["step"] == "program"]
    if prog and prog[-1].get("release") not in limits["released_firmware"]:
        out.append("FIRMWARE_NOT_RELEASED")
    if prog and not prog[-1].get("debug_port_locked"):
        out.append("DEBUG_PORT_OPEN")
    if registry.get(board["serial"], board["device_key_fingerprint"]) != board["device_key_fingerprint"]:
        out.append("DUPLICATE_SERIAL")
    if any(fp == board["device_key_fingerprint"] and s != board["serial"] for s, fp in registry.items()):
        out.append("DUPLICATE_KEY")
    return sorted(set(out))
