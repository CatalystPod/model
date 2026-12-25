"""CP-K1 screening: annualised cost of coastal hosting, a shore-powered retrievable pod
and a seabed observation node at equal useful output.

SCREENING ONLY. Inputs K1-Axx are flagged assumptions (subsea/K1.md) until issues #2 and #4
release reviewed values. Constant 2026 USD. Run: python3 subsea/models/k1_breakeven.py
"""
from dataclasses import dataclass, replace

H = 8760.0


def crf(r, n):
    return r/(1 - (1 + r)**-n) if r else 1/n


@dataclass(frozen=True)
class P:
    it_kw: float = 250.0
    rate: float = 0.09
    life: float = 20.0
    energy: float = 0.10          # $/kWh
    # coastal
    land_capex: float = 14000.0   # $/kW IT
    land_pue: float = 1.40
    land_om: float = 600.0        # $/kW-yr
    land_ins: float = 0.003       # of capex per year
    land_down_h: float = 8.8      # h/yr routine downtime, applied to both options
    # subsea pod
    pod_capex: float = 20000.0    # $/kW IT, module without IT
    pod_pue: float = 1.10
    pod_om: float = 300.0         # $/kW-yr shore staff and monitoring
    cable_km: float = 5.0
    cable_per_km: float = 1.0e6
    shore_fixed: float = 1.5e6    # shore conversion and landing
    permit_capex: float = 1.5e6
    env_monitor: float = 2.5e5    # $/yr
    marine_ins: float = 0.015
    install_days: float = 15.0
    # intervention campaign
    day_rate: float = 1.0e5       # vessel plus ROV spread, $/day
    mob: float = 3.0e5            # per campaign
    work_days: float = 4.0
    weather: float = 0.5          # standby days per work day
    refurb: float = 0.05          # of pod capex per recovery
    emergency_p: float = 0.05     # unplanned recovery per year held as reserve
    it_capex: float = 12000.0     # $/kW, 5-year refresh; same hardware in both options
    it_life: float = 5.0
    sealed_spares: float = 0.05   # extra installed IT to ride through attrition
    f_min: float = 0.2            # recoveries/yr forced by the 5-year IT refresh
    # downtime case
    out_days: float = 14.0        # outage per intervention
    replace_cost: float = 1.0     # $/kW-h of replacement compute


CASE_1 = dict(out_days=14.0, replace_cost=1.0)    # planned, interruptible work
CASE_2 = dict(out_days=45.0, replace_cost=5.0)    # missed weather window, critical work


def scale(p):
    """Marine work grows sub-linearly with capacity (K1-A20)."""
    return max(1.0, (p.it_kw/250.0)**0.6)


def campaign(p):
    return p.mob + p.work_days*scale(p)*(1 + p.weather)*p.day_rate


def coastal(p):
    cap = p.land_capex*p.it_kw
    return dict(facility=cap*crf(p.rate, p.life), it=p.it_capex*p.it_kw*crf(p.rate, p.it_life),
                energy=p.it_kw*H*p.land_pue*p.energy, om=p.land_om*p.it_kw,
                insurance=cap*p.land_ins, downtime=p.land_down_h*p.it_kw*p.replace_cost)


def subsea(p, f):
    pod = p.pod_capex*p.it_kw
    install = p.mob + p.install_days*scale(p)*(1 + p.weather)*p.day_rate
    marine = pod + p.cable_km*p.cable_per_km + p.shore_fixed
    c = campaign(p)
    # Decommissioning campaign funded by a sinking payment.
    sink = c*p.rate/((1 + p.rate)**p.life - 1) if p.rate else c/p.life
    outage = p.out_days*24*p.it_kw*p.replace_cost
    routine = p.land_down_h*p.it_kw*p.replace_cost      # same routine downtime as on land
    return dict(facility=(marine + install + p.permit_capex)*crf(p.rate, p.life),
                it=p.it_capex*p.it_kw*(1 + p.sealed_spares)*crf(p.rate, p.it_life),
                energy=p.it_kw*H*p.pod_pue*p.energy, om=p.pod_om*p.it_kw + p.env_monitor,
                insurance=marine*p.marine_ins, removal=sink,
                reserve=p.emergency_p*(c + outage),
                vessels=f*c, refurb=f*p.refurb*pod, downtime=f*outage + routine)


def total(d):
    return sum(d.values())


def breakeven(p):
    """Recovery frequency at which subsea equals coastal cost. Negative means no crossing."""
    slope = total(subsea(p, 1.0)) - total(subsea(p, 0.0))
    return (total(coastal(p)) - total(subsea(p, 0.0)))/slope


def verdict(p):
    f = breakeven(p)
    if f < 0:
        return "no crossing"
    return "crossing" if f >= p.f_min else "crossing below refresh minimum"


def parity_land_capex(p):
    """Coastal facility capex, $/kW, at which the options tie at the forced recovery rate."""
    gap = total(subsea(p, p.f_min)) - total(coastal(p))
    return p.land_capex + gap/(p.it_kw*(crf(p.rate, p.life) + p.land_ins))


# one-at-a-time ranges: (subsea-favourable, subsea-adverse)
RANGES = dict(land_capex=(25000, 10000), land_pue=(1.6, 1.15), energy=(0.25, 0.05),
              pod_capex=(8000, 50000), pod_pue=(1.07, 1.20), cable_km=(1, 20),
              cable_per_km=(4e5, 2.5e6), day_rate=(4e4, 1.5e5), weather=(0.2, 2.0),
              marine_ins=(0.005, 0.04), permit_capex=(5e5, 5e6), env_monitor=(1e5, 1e6),
              rate=(0.05, 0.14), emergency_p=(0.01, 0.2), sealed_spares=(0.0, 0.15),
              shore_fixed=(5e5, 4e6))


def favourable(p, share=1.0):
    """Move every ranged input except the discount rate `share` of the way to its favourable end."""
    return replace(p, **{k: getattr(p, k) + share*(v[0] - getattr(p, k))
                         for k, v in RANGES.items() if k != "rate"})


def optimism_needed(p):
    """Smallest share of simultaneous favourable movement that reaches parity at f_min."""
    gap = lambda x: total(subsea(x, x.f_min)) - total(coastal(x))
    if gap(p) <= 0:
        return 0.0
    if gap(favourable(p)) > 0:
        return None
    lo, hi = 0.0, 1.0
    for _ in range(60):
        mid = (lo + hi)/2
        lo, hi = (mid, hi) if gap(favourable(p, mid)) > 0 else (lo, mid)
    return hi


@dataclass(frozen=True)
class Node:
    """Seabed observation node on an EXISTING cabled observatory (K1-A21..A27)."""
    kw: float = 2.0
    capex: float = 1.5e6
    life: float = 10.0
    incr_days: float = 1.5        # share of an already scheduled annual cruise
    turns: float = 1.0
    sensor_gbps: float = 1.0
    port_gbps: float = 10.0
    duty: float = 0.5
    reduction: float = 0.95


def node_compare(n=Node(), p=P()):
    """Same data products: process at the seabed, or stream raw and process ashore."""
    seabed = n.capex*crf(p.rate, n.life) + n.turns*n.incr_days*p.day_rate
    lp = replace(p, it_kw=n.kw)
    shore = total(coastal(lp))
    raw_tb = n.sensor_gbps*n.duty/8*31557600/1e3
    lost_tb = max(0.0, n.sensor_gbps*n.duty - n.port_gbps)/8*31557600/1e3
    return dict(seabed=seabed, shore=shore, raw_tb_yr=raw_tb, unshippable_tb_yr=lost_tb,
                value_needed_per_tb=None if lost_tb == 0 else (seabed - shore)/lost_tb)


def per_1000_jobs(annual_usd_per_kw, node_kw=10.0, tokens_s=0.35*24525, use=0.5, accepted=0.97, tokens=500):
    """Session 1 job definition: $ per 1,000 accepted jobs for a yearly cost per IT kW.
    node_kw is our assumption K1-A28; the rest are the comparator's draft inputs."""
    jobs = tokens_s*use*accepted/tokens*8766*3600
    return annual_usd_per_kw*node_kw/jobs*1000


def main():
    b = P()
    print("BASE, annual $k at f=f_min, planned case")
    p = replace(b, **CASE_1)
    a, s = coastal(p), subsea(p, p.f_min)
    for k in sorted(set(a) | set(s)):
        print("  %-10s coastal %9.0f  subsea %9.0f" % (k, a.get(k, 0)/1e3, s.get(k, 0)/1e3))
    print("  %-10s coastal %9.0f  subsea %9.0f" % ("TOTAL", total(a)/1e3, total(s)/1e3))
    print("\nBREAK-EVEN recovery frequency per year (forced minimum %.2f)" % b.f_min)
    print("%8s %6s %10s %10s  %-32s %s" % ("IT kW", "case", "f* base", "f* favour", "favourable verdict", "optimism  parity land $/kW"))
    for kw in (250, 1000, 5000, 24000):
        for name, cs in (("1", CASE_1), ("2", CASE_2)):
            p = replace(b, it_kw=kw, **cs)
            q = favourable(p)
            print("%8d %6s %10.2f %10.2f  %-32s %7.2f %14.0f" % (kw, name, breakeven(p), breakeven(q), verdict(q), optimism_needed(p), parity_land_capex(p)))
    print("\nONE AT A TIME, 1 MW, case 1: subsea minus coastal, $k/yr at f_min")
    p = replace(b, it_kw=1000.0, **CASE_1)
    g = lambda x: (total(subsea(x, x.f_min)) - total(coastal(x)))/1e3
    print("  base %.0f" % g(p))
    rows = [(k, g(replace(p, **{k: lo})), g(replace(p, **{k: hi}))) for k, (lo, hi) in RANGES.items()]
    for k, lo, hi in sorted(rows, key=lambda r: -abs(r[2] - r[1])):
        print("  %-14s favourable %8.0f  adverse %8.0f" % (k, lo, hi))
    print("\nCOMPARATOR CROSS-WALK, subsea premium per 1,000 accepted jobs, case 1 at f_min")
    for label, q in (("K1 baseline", p), ("comparator terms: 13.87 c/kWh, 10 %, 10 yr", replace(p, energy=0.1387, rate=0.10, life=10.0))):
        for kw in (250.0, 1000.0, 24000.0):
            z = replace(q, it_kw=kw)
            prem = (total(subsea(z, z.f_min)) - total(coastal(z)))/kw
            print("  %-44s %6.0f kW: $%6.0f/kW-yr = $%.2f" % (label, kw, prem, per_1000_jobs(prem)))
    print("\nOBSERVATION NODE on an existing cable")
    for s in (1.0, 10.0, 40.0):
        r = node_compare(Node(sensor_gbps=s))
        print("  sensor %4.0f Gb/s:" % s, {k: (None if v is None else round(v)) for k, v in r.items()})


if __name__ == "__main__":
    main()
