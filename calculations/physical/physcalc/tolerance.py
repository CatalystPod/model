"""CP-C3: tolerance stacks and gauge logic. Contributor tolerances are proposed allocations, not supplier data."""
import math

STACKS = {
    "rack in bay": dict(nominal_gap=40.0, min_gap=10.0, contributors={"bay width": 8.0, "liner thickness": 5.0, "rack width": 3.0, "rack plumb over height": 6.0, "floor datum position": 4.0}),
    "service module to port plate": dict(nominal_gap=12.0, min_gap=3.0, contributors={"port plate position": 3.0, "module frame": 2.0, "guide pin clearance": 1.0, "thermal growth": 1.5}),
    "hose assembly reach": dict(nominal_gap=60.0, min_gap=15.0, contributors={"hose length": 15.0, "manifold port position": 6.0, "rack position": 10.0, "coupling engagement": 3.0, "service slack": 8.0}),
}

def stack(name):
    s = STACKS[name]; c = s["contributors"].values()
    wc, rss = sum(c), math.sqrt(sum(t * t for t in c))
    return dict(name=name, nominal=s["nominal_gap"], minimum=s["min_gap"], worst_case=s["nominal_gap"] - wc, rss=s["nominal_gap"] - rss,
                ok_worst=s["nominal_gap"] - wc >= s["min_gap"], ok_rss=s["nominal_gap"] - rss >= s["min_gap"])

def thermal_growth(length_mm, dt, alpha):
    return length_mm * dt * alpha

PORT_KEYS = ("service", "size", "gender", "medium", "pressure_class", "key_code")

def mate(port, mating):
    """Reject any port pair that is not fully declared and complementary."""
    faults = [f"{k}: undeclared" for k in PORT_KEYS if not port.get(k) or not mating.get(k)]
    if faults: return dict(accept=False, faults=faults)
    faults = [f"{k}: {port[k]} vs {mating[k]}" for k in PORT_KEYS if k != "gender" and port[k] != mating[k]]
    if port["gender"] == mating["gender"]: faults.append("gender: same")
    return dict(accept=not faults, faults=faults)

def egress(clear_width_mm, required_mm, obstructions=()):
    left = clear_width_mm - sum(obstructions)
    return dict(clear=left, accept=left >= required_mm)
