"""CP-F2: signal chains, error budgets, quality assessment, bus timing.

Output is an observation with a quality. There is no actuator field, so a bad
input cannot become a command here.
"""
import math

WATER_RHO, WATER_CP = 997.0, 4180.0
# NAMUR NE 43 style limits. Confirm against the selected transmitter and input card.
FAULT_LOW_MA, FAULT_HIGH_MA, RANGE_LOW_MA, RANGE_HIGH_MA = 3.6, 21.0, 3.8, 20.5


def rtd_class_a(t):
    """IEC 60751 class A tolerance in K, from manufacturer publications."""
    return 0.15 + 0.002 * abs(t)


def combine(terms):
    """Independent limits: root-sum-square and worst case. Both are half-widths."""
    return {"rss": math.sqrt(sum(v * v for v in terms.values())), "worst": sum(abs(v) for v in terms.values())}


def quantisation(span, bits):
    return span / (2 ** bits - 1) / 2


def heat(flow_lpm, dt):
    return flow_lpm / 60000 * WATER_RHO * WATER_CP * dt


def heat_error(flow_lpm, dt, flow_err_rel, dt_err):
    """Relative error of Q = rho V cp dT, first order, independent terms."""
    return math.hypot(flow_err_rel, dt_err / dt)


def rtu_cycle_ms(slaves, registers, baud, turnaround_ms, bits_per_char=11):
    """Modbus RTU poll cycle for FC03: 8-byte request, 5 + 2n reply, two 3.5-character gaps."""
    char = bits_per_char / baud * 1e3
    gap = 3.5 * char if baud <= 19200 else 1.75
    return slaves * ((8 + 5 + 2 * registers) * char + 2 * gap + turnaround_ms)


def stale_after_ms(cycle_ms, retries, timeout_ms, slaves_down=1):
    """Oldest legitimate age: two cycles, plus every retry on the slaves assumed dead."""
    return 2 * cycle_ms + slaves_down * (retries + 1) * timeout_ms


def scale(ma, lo, hi):
    return lo + (ma - 4) / 16 * (hi - lo)


def assess(channel, sample, now_ms, peer=None):
    """Return {'value','quality','reason'}. Checks run from transport to plausibility."""
    bad = lambda why: {"value": None, "unit": channel["unit"], "quality": "bad", "reason": why}
    cal = channel.get("calibration")
    if not cal or cal["range"] != [channel["lo"], channel["hi"]]:
        return bad("scale_not_as_calibrated")  # catches a reversed or edited range
    for ma, expected in cal["points"]:
        if abs(scale(ma, channel["lo"], channel["hi"]) - expected) > cal["tolerance"]:
            return bad("scale_not_as_calibrated")
    if sample is None:
        return bad("no_response")
    if now_ms - sample["t_ms"] > channel["stale_ms"]:
        return bad("stale")
    if sample["t_ms"] > now_ms:
        return bad("time_in_future")
    if not sample.get("crc_ok", True):
        return bad("transport_error")
    ma = sample["ma"]
    if not math.isfinite(ma):
        return bad("not_a_number")
    if ma <= FAULT_LOW_MA:
        return bad("open_circuit")
    if ma >= FAULT_HIGH_MA:
        return bad("short_circuit")
    value = scale(ma, channel["lo"], channel["hi"])
    why = None
    if not RANGE_LOW_MA <= ma <= RANGE_HIGH_MA:
        why = "out_of_range"
    elif peer is not None and abs(value - peer) > channel["max_disagreement"]:
        why = "disagrees_with_peer"
    return {"value": round(value, 4), "unit": channel["unit"], "quality": "uncertain" if why else "good", "reason": why}


def chains():
    """The three worked chains of electronics/F2.md. All instrument limits marked 'assumed' there."""
    span = 50.0
    t = combine({"rtd_class_a_at_25C": rtd_class_a(25), "transmitter": 0.1, "input_card_0.2pct_span": 0.002 * span, "quantisation_12bit": quantisation(span, 12), "ambient_drift": 0.05})
    pair = combine({"matched_rtd_a": 0.05, "matched_rtd_b": 0.05, "shared_card_noise": 0.02})
    flow = combine({"meter_0.5pct": 0.005, "pulse_or_mA_input": 0.002})
    amps = combine({"ct_class_0.5": 0.005, "meter_class_0.2": 0.002})
    return {"supply_temperature_K": t,
            "loop_heat_relative": {"dT_K": 10, "unmatched_rss": heat_error(60, 10, flow["rss"], math.sqrt(2) * t["rss"]), "matched_rss": heat_error(60, 10, flow["rss"], pair["rss"]),
                                   "unmatched_rss_at_5K": heat_error(60, 5, flow["rss"], math.sqrt(2) * t["rss"])},
            "feeder_power_relative": amps}
