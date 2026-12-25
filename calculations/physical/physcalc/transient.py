"""CP-E3: lumped bounding transients. A screen for test planning, never evidence of safe time margin."""
import math

def capacity_kj_k(i, room_m3, equip_kg):
    return room_m3 * i("air.rho") * i("air.cp") / 1000 + equip_kg * i("tr.cpmetal") * i("tr.serverfrac") / 1000

def time_to_limit(i, heat_kw, room_m3, equip_kg, start, limit, residual_kw=0.0, extra_kj_k=0.0):
    """Seconds for the mixed-air node to rise from start to limit."""
    net = heat_kw - residual_kw
    if net <= 0: return float("inf")
    return (capacity_kj_k(i, room_m3, equip_kg) + extra_kj_k) * (limit - start) / net

def airflow_kw_k(i, heat_kw):
    """Heat capacity rate of the server airflow. Metal in the air stream cannot absorb more than this per K of difference."""
    return heat_kw / i("air.dt")

def two_node_time(i, heat_kw, room_m3, equip_kg, start, limit, ua_kw_k=None):
    """Seconds for mixed air to reach limit when equipment metal absorbs heat at a finite rate (default: the airflow bound)."""
    if limit <= start: return 0.0
    ua = airflow_kw_k(i, heat_kw) if ua_kw_k is None else ua_kw_k
    ca = capacity_kj_k(i, room_m3, 0); cm = capacity_kj_k(i, room_m3, equip_kg) - ca
    k, gap = ua * (1 / ca + 1 / cm), heat_kw / ca / (ua * (1 / ca + 1 / cm))
    rise = lambda s: (heat_kw * s + cm * gap * (1 - math.exp(-k * s))) / (ca + cm)
    lo, hi = 0.0, (ca + cm) * (limit - start) / heat_kw
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if rise(mid) < limit - start else (lo, mid)
    return hi

def loop_time(i, kw, limit_rise): 
    """Seconds for the liquid inventory to warm by limit_rise with no rejection."""
    return i("tr.loop_l_per_kw") * kw * i("liq.rho") / 1000 * i("liq.cp") / 1000 * limit_rise / kw

def hot_inlet(i, supply, recirc=None):
    """Worst inlet with hot-aisle air mixing in, against the room mean that hides it."""
    r = i("tr.recirc") if recirc is None else recirc
    exhaust = supply + i("air.dt") / (1 - r)
    inlet = supply + r * i("air.dt") / (1 - r)
    return dict(inlet=inlet, exhaust=exhaust, room_mean=(inlet + exhaust) / 2)

def max_recirc(i, supply, limit):
    """Recirculated share at which the hottest inlet reaches the limit with cooling still running."""
    return (limit - supply) / (limit - supply + i("air.dt"))

def altitude_limit(base, elev_m): return base - max(0.0, elev_m - 900) / 300

def buffer_l(i, kw, seconds, dt): return kw * seconds / (i("liq.rho") / 1000 * i("liq.cp") / 1000 * dt)

FAILURES = [
    dict(case="fan loss", initial="rated heat, supply at setpoint, one fan group stopped", measure="inlet at 3 heights per rack, fan speed, aisle pressure", abort="any inlet at allowable limit less instrument error, or rise rate above limit", reference="OEM inlet maximum"),
    dict(case="blocked intake", initial="rated heat, 100% then 50% intake area", measure="inlet at 3 heights, coil face pressure drop, airflow", abort="pressure drop beyond fan curve, or any inlet limit", reference="fan curve and OEM inlet maximum"),
    dict(case="stuck sensor", initial="rated heat, control sensor frozen at setpoint", measure="independent reference sensors, supply temperature, trip status", abort="reference sensor reaches limit without independent trip", reference="independent trip specification"),
    dict(case="loss of external rejection", initial="hottest design hour, loop at supply target, rejection stopped", measure="loop supply and return, inlet, UPS state, pump power", abort="loop supply maximum or inlet limit", reference="OEM liquid and inlet maxima"),
]

def review(margin_s, required_s):
    """Unknown margin fails."""
    if margin_s is None or required_s is None: return "fail: margin unknown"
    return "pass" if margin_s >= required_s else "fail: margin short"
