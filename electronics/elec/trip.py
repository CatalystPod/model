"""CP-F5: arithmetic for trip response time. A screening aid, not a safety calculation.

Published figures come from search excerpts (electronics/sources.md, level S).
None is a selected device. Each chain is (fastest, slowest) in seconds.
"""
import math

LOGIC = (0.02, 0.02)             # contact-extension relay release, "under 20 ms"; full safety relay not found
CONTACTOR = (0.035, 0.056)       # 115 A class: 35 to 41 ms opening plus 15 ms arcing
FLOW_SWITCH = (1.0, 10.0)        # thermal dispersion switches, all models seen
PROBE_TAU = 8.0                  # bare HVAC probe, 63 % of a step, medium not stated


def chain(*parts):
    return sum(p[0] for p in parts), sum(p[1] for p in parts)


def lagging_rise(rate, tau, t):
    """What a first-order probe shows when the true temperature climbs at `rate` K/s."""
    return rate * (t - tau * -math.expm1(-t / tau))
