"""CP-L3 screening: time-resolved stored energy and radiator temperature over an orbit.

SCREENING ONLY. Circular orbit, cylindrical shadow, two thermal nodes, constant Earth fluxes.
It cannot show mission survival or flight readiness. Assumptions L3-Axx are in space/L3.md.
Run: python3 space/models/l3_energy_thermal.py
"""
from dataclasses import dataclass, replace
import math

SIGMA = 5.670374e-8
MU = 3.986004418e14
RE = 6.371e6


def period_s(alt_km):
    return 2*math.pi*math.sqrt((RE + alt_km*1e3)**3/MU)


def eclipse_fraction(alt_km, beta_deg):
    """Cylindrical-shadow eclipse fraction for a circular orbit."""
    r = RE + alt_km*1e3
    b = math.radians(abs(beta_deg))
    if b >= math.asin(RE/r):
        return 0.0
    return math.acos(math.sqrt(r*r - RE*RE)/(r*math.cos(b)))/math.pi


@dataclass(frozen=True)
class Env:
    name: str
    beta: float          # deg
    solar: float         # W/m2
    albedo: float
    earth_ir: float      # W/m2
    alpha: float         # radiator solar absorptance
    f_sun: float         # projected sunlit fraction of radiator area
    array: float         # array output multiplier relative to beginning of life
    batt: float          # usable capacity multiplier


# L3-A02..A05. Flux bounds from the evidence register (L-E21, L-E22) where available.
HOT = Env("hot attitude, no eclipse, end of life", 75, 1414, 0.35, 260, 0.20, 0.25, 0.85, 0.80)
COLD = Env("cold, longest eclipse, beginning of life", 0, 1322, 0.20, 220, 0.08, 0.0, 1.00, 1.00)
EOL = Env("end of life, longest eclipse", 0, 1322, 0.30, 240, 0.20, 0.10, 0.85, 0.80)
CASES = (HOT, COLD, EOL)


@dataclass(frozen=True)
class Craft:
    alt_km: float = 550.0
    array_w: float = 1500.0       # W at bus, beginning of life, sun-pointed, 1361 W/m2
    batt_wh: float = 1200.0       # beginning-of-life nameplate
    dod_max: float = 0.30         # of present capacity
    eta_chg: float = 0.95
    eta_dis: float = 0.95
    bus_w: float = 100.0          # always on, dissipated in the payload node (conservative)
    compute_w: float = 500.0
    conv_loss: float = 0.08       # conversion loss as a fraction of load, dissipated on board
    idle: float = 0.10            # compute idle power fraction
    rad_m2: float = 1.5
    eps: float = 0.85
    f_earth: float = 0.25         # radiator view factor to Earth
    g_link: float = 60.0          # W/K, payload to radiator
    c_pay: float = 1.8e4          # J/K
    c_rad: float = 9.0e3          # J/K
    t_max: float = 50.0           # degC payload interface
    t_min: float = -20.0
    heater_on: float = -10.0      # degC thermostat
    heater_w: float = 150.0


def env_load(c, e, sunlit):
    """W absorbed by the radiator from sun, albedo and Earth infrared."""
    s = (e.alpha*e.solar*(e.f_sun + e.albedo*c.f_earth)) if sunlit else 0.0
    return c.rad_m2*(s + c.eps*e.earth_ir*c.f_earth)


def simulate(c, e, duty, orbits=20, dt=10.0, compute_on=True):
    """Compute runs from orbital noon outward until `duty` of the orbit is used.
    The last orbit is recorded. The battery starts full."""
    per = period_s(c.alt_km)
    fe = eclipse_fraction(c.alt_km, e.beta)
    n = int(round(per/dt))
    dt = per/n
    cap = c.batt_wh*e.batt*3600.0
    en, tp, tr = cap, 283.15, 278.15
    hist, tally = [], dict(solar=0.0, spill=0.0, load=0.0, batt_loss=0.0, heat=0.0, env=0.0, rad=0.0)
    unserved = 0.0
    for k in range(orbits*n):
        ph = (k % n + 0.5)/n                         # 0 = noon, 0.5 = midnight
        off = min(ph, 1 - ph)                        # distance from noon
        sun = off < 0.5 - fe/2
        run = compute_on and off < duty/2
        cp = c.compute_w*(1.0 if run else c.idle) if compute_on else 0.0
        heater = c.heater_w if tp < c.heater_on + 273.15 else 0.0
        load = (c.bus_w + cp + heater)*(1 + c.conv_loss)
        gen = c.array_w*e.array*e.solar/1361.0 if sun else 0.0
        net = gen - load
        spill = loss = 0.0
        if net >= 0:
            put = min(net*c.eta_chg, (cap - en)/dt)
            en += put*dt
            spill = net - put/c.eta_chg
            loss = put/c.eta_chg - put
        else:
            draw = -net/c.eta_dis
            if draw*dt > en:
                unserved += (draw*dt - en)*c.eta_dis
                draw = en/dt
            en -= draw*dt
            loss = draw*(1 - c.eta_dis)
        q = load + loss
        link = c.g_link*(tp - tr)
        ql = env_load(c, e, sun)
        qr = c.eps*SIGMA*c.rad_m2*tr**4
        if k == (orbits - 1)*n:
            hist, tally = [], {x: 0.0 for x in tally}
            tp0, tr0 = tp, tr
        tp += (q - link)/c.c_pay*dt
        tr += (link + ql - qr)/c.c_rad*dt
        for key, v in (("solar", gen), ("spill", spill), ("load", load), ("batt_loss", loss),
                       ("heat", q), ("env", ql), ("rad", qr)):
            tally[key] += v*dt
        hist.append((k % n*dt, sun, run, en/cap, tp - 273.15, tr - 273.15, q))
    socs = [h[3] for h in hist]
    tps = [h[4] for h in hist]
    drift = hist[-1][3] - hist[0][3]
    stored = c.c_pay*(tp - tp0) + c.c_rad*(tr - tr0)
    resid = (tally["heat"] + tally["env"] - tally["rad"] - stored)/max(tally["rad"], 1)
    why = []
    if unserved > 0:
        why.append("battery empty")
    elif 1 - min(socs) > c.dod_max + 1e-9:
        why.append("depth of discharge")
    if max(tps) > c.t_max:
        why.append("over-temperature")
    if min(tps) < c.t_min:
        why.append("under-temperature")
    return dict(case=e.name, duty=duty, eclipse=fe, soc_min=min(socs), soc_drift=drift, t_pay_max=max(tps),
                t_pay_min=min(tps), t_rad_min=min(h[5] for h in hist), heat_mean_w=tally["heat"]/per,
                spill_w=tally["spill"]/per, heat_residual=resid, ok=not why, why=why, hist=hist)


def duty_range(c, e, step=0.05):
    """(lowest, highest) feasible duty on a grid, or None. A cold case can need a minimum duty."""
    n = round(1/step)
    good = [i for i in range(n + 1) if simulate(c, e, i/n, orbits=12, dt=30.0)["ok"]]
    if not good:
        return None
    assert good == list(range(good[0], good[-1] + 1)), "feasible set is not one interval"
    return good[0]/n, good[-1]/n


def radiator_lower_bound(q_w, t_rad_c, eps, q_env=0.0):
    """Area, m2, needed to reject q_w at a uniform temperature. q_env=0 gives the strict bound."""
    net = eps*SIGMA*(t_rad_c + 273.15)**4 - q_env
    return math.inf if net <= 0 else q_w/net


def main():
    c = Craft()
    print("orbit %.1f min; eclipse at beta 0: %.1f %%" % (period_s(c.alt_km)/60, 100*eclipse_fraction(c.alt_km, 0)))
    print("\nTIME-RESOLVED CASES, compute %g W" % c.compute_w)
    for e in CASES:
        for d in (0.3, 0.6, 1.0):
            r = simulate(c, e, d)
            print("  %-42s duty %.1f  SoCmin %.2f  Tpay %5.1f..%5.1f C  heat %4.0f W  %s" % (
                e.name, d, r["soc_min"], r["t_pay_min"], r["t_pay_max"], r["heat_mean_w"], "ok" if r["ok"] else "INFEASIBLE: " + ", ".join(r["why"])))
    print("\nPAYLOAD OFF, only bus load and the %g W heater, limit %g C" % (c.heater_w, c.t_min))
    for a in (1.0, 1.5, 3.0):
        for e in (COLD, EOL):
            r = simulate(replace(c, rad_m2=a), e, 0, compute_on=False)
            print("  radiator %.1f m2, %-42s T %6.1f..%5.1f C  heat %3.0f W  %s" % (
                a, e.name, r["t_pay_min"], r["t_pay_max"], r["heat_mean_w"], "ok" if r["ok"] else "INFEASIBLE: " + ", ".join(r["why"])))
    print("\nPROFILE, end-of-life eclipse, duty 0.3")
    h = simulate(c, EOL, 0.3)["hist"]
    print("  min   sun run  SoC   Tpay   Trad  heatW")
    for i in range(0, len(h), len(h)//12):
        t, s, ru, so, a, b, q = h[i]
        print("  %4.0f  %3d %3d  %.3f %6.1f %6.1f %6.0f" % (t/60, s, ru, so, a, b, q))
    print("\nFEASIBLE DUTY RANGE, 5 % grid, idle power still on at zero duty")
    print("  compute W   radiator m2 | hot        cold       end-of-life")
    for w in (250, 500, 1000):
        for a in (1.0, 1.5, 3.0):
            v = [duty_range(replace(c, compute_w=w, rad_m2=a), e) for e in CASES]
            print("  %8d %12.1f  | %s" % (w, a, "  ".join("none     " if x is None else "%.2f-%.2f" % x for x in v)))
    print("\nRADIATIVE LOWER BOUND, m2 per kW rejected, emittance %.2f" % c.eps)
    for t in (0, 20, 40, 60):
        print("  %3d C: no environment %.2f, hot environment %.2f" % (t, radiator_lower_bound(1000, t, c.eps),
              radiator_lower_bound(1000, t, c.eps, env_load(c, HOT, True)/c.rad_m2)))


if __name__ == "__main__":
    main()
