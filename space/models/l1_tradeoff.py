"""CP-L1 screening: onboard processing against equivalent ground processing.

SCREENING ONLY. Constant 2026 USD. Assumptions L1-Axx are in space/L1.md and stay flagged until
issues #2 and #4 release reviewed values. Run: python3 space/models/l1_tradeoff.py
"""
from dataclasses import dataclass, replace


def crf(r, n):
    return r/(1 - (1 + r)**-n)


@dataclass(frozen=True)
class Payload:
    """Added cost of a 500 W-class processing payload on a host that flies anyway."""
    compute_w: float = 500.0
    duty: float = 0.45            # rounded down from the L3 hot case for this radiator
    mass_kg: float = 96.0         # L2 allocated mass, with its share of array, battery and radiator
    launch: float = 7000.0        # $/kg, L-E19
    hardware: float = 5.0e6       # flight unit, qualification and software
    host: float = 2.0e6           # accommodation, integration and test
    ops: float = 4.0e5            # $/yr
    ins: float = 0.08             # one-time, of insured value
    licence: float = 2.0e5        # one-time
    disposal: float = 0.03        # of capital, reserve
    p_loss: float = 0.10          # launch and early-life loss, priced as replenishment
    life: float = 5.0
    rate: float = 0.10

    @property
    def capital(self):
        base = self.mass_kg*self.launch + self.hardware + self.host
        return base*(1 + self.ins + self.disposal + self.p_loss) + self.licence

    @property
    def annual(self):
        return self.capital*crf(self.rate, self.life) + self.ops

    @property
    def kwh_year(self):
        return self.compute_w/1e3*self.duty*8766


@dataclass(frozen=True)
class Mission:
    name: str
    raw_gb_day: float
    useful: float                 # fraction of raw data that a user accepts
    kept: float                   # fraction downlinked after onboard processing, before false discard
    false_discard: float          # fraction of useful data wrongly dropped
    value_gb: float               # $ per useful GB delivered (placeholder, L1-A12)
    cap_gb_day: float = 144.0     # one-station capacity from L5
    dl_cost_gb: float = 8.3       # $/GB, from contact price and pass rate
    ground_cost_gb: float = 0.05  # $/GB to process on the ground


M1 = Mission("Earth observation filtering", 300, 0.33, 0.33, 0.03, 20.0)
M2 = Mission("Delayed science processing", 1500, 0.05, 0.05, 0.01, 20.0)


def discard_loss(m):
    return m.raw_gb_day*365.25*m.useful*m.false_discard*m.value_gb


def breakeven_reduction(m, p):
    """Link not limiting: the data reduction at which avoided downlink pays for the payload.
    Returns (needed, achievable). needed > achievable means no crossing."""
    raw_cost = m.raw_gb_day*365.25*(m.dl_cost_gb + m.ground_cost_gb)
    return (p.annual + discard_loss(m))/raw_cost, 1 - m.kept*(1 - m.false_discard)


def constrained(m, p):
    """Link limiting: extra useful data delivered per year and the value per GB that pays for it."""
    ground = min(m.raw_gb_day, m.cap_gb_day)*m.useful
    sent = min(m.raw_gb_day*m.kept*(1 - m.false_discard), m.cap_gb_day)
    onboard = sent*m.useful/m.kept
    gain = (onboard - ground)*365.25
    return dict(ground=ground, onboard=onboard, gain_gb_yr=gain,
                breakeven_value_gb=None if gain <= 0 else p.annual/gain)


def stations_alternative(m, price_min=25.0, gb_min=3.0):
    """Annual cost of buying enough contacts to move all raw data instead."""
    return m.raw_gb_day*365.25*price_min/gb_min


def net_annual(m, p):
    """Benefit minus cost against sending raw data through bought contacts."""
    needed, achieved = breakeven_reduction(m, p)
    saved = achieved*m.raw_gb_day*365.25*(m.dl_cost_gb + m.ground_cost_gb)
    return saved - discard_loss(m) - p.annual


def false_discard_limit(m, p):
    """False-discard rate that erases the saving, or None when there is no saving to erase."""
    gross = net_annual(replace(m, false_discard=0.0), p)
    if gross <= 0:
        return None
    c = m.raw_gb_day*365.25
    # dropped data also saves its own downlink
    return gross/(c*(m.useful*m.value_gb - m.kept*(m.dl_cost_gb + m.ground_cost_gb)))


def discard_value_limit(m, p):
    """$ per wrongly dropped useful GB that erases the saving at the stated false-discard rate."""
    gross = net_annual(m, p) + discard_loss(m)
    return None if gross <= 0 else gross/(m.raw_gb_day*365.25*m.useful*m.false_discard)


def general_compute(p, ground_kwh=0.74):
    """$ per IT kWh, on orbit against ground. ground_kwh is all-in, from the K1 coastal case at 1 MW."""
    return dict(orbit=p.annual/p.kwh_year, ground=ground_kwh, ratio=p.annual/p.kwh_year/ground_kwh)


def launch_only_kwh(price_kg, kg_per_kw=150.0, duty=0.95, life=5.0, rate=0.10):
    """Launch charge alone per IT kWh, with free hardware, at a fleet-scale specific mass."""
    return price_kg*kg_per_kw*crf(rate, life)/(8766*duty)


def launch_price_limit(target_kwh, kg_per_kw=150.0, duty=0.95, life=5.0, rate=0.10):
    return target_kwh*8766*duty/(kg_per_kw*crf(rate, life))


def main():
    p = Payload()
    print("payload capital $%.2fM, annual $%.2fM, %.0f kWh/yr" % (p.capital/1e6, p.annual/1e6, p.kwh_year))
    for m in (M1, M2):
        n, a = breakeven_reduction(m, p)
        c = constrained(m, p)
        print("\n%s: raw %g GB/day" % (m.name, m.raw_gb_day))
        print("  link bought: needs reduction %.2f, achieves %.2f -> %s" % (n, a, "crossing" if n <= a else "no crossing"))
        print("  net against buying contacts $%.2fM/yr (raw contacts cost $%.2fM/yr)" % (net_annual(m, p)/1e6, stations_alternative(m)/1e6))
        fl, vl = false_discard_limit(m, p), discard_value_limit(m, p)
        print("  false-discard rate that erases the saving: %s; value per dropped GB that erases it: %s" % (
            "no saving to erase" if fl is None else ("%.3f" % fl if fl < 1 else "not reached at $%g/GB" % m.value_gb),
            "no saving to erase" if vl is None else "$%.0f" % vl))
        print("  link fixed at %g GB/day: useful %.0f -> %.0f GB/day, pays above $%s per useful GB" % (
            m.cap_gb_day, c["ground"], c["onboard"], "n/a" if c["breakeven_value_gb"] is None else "%.0f" % c["breakeven_value_gb"]))
        print("  same useful GB by buying contacts: $%.0f" % (m.dl_cost_gb/m.useful))
        lo = (p.annual)/(365.25*(a*(m.dl_cost_gb + m.ground_cost_gb) - m.useful*m.false_discard*m.value_gb))
        print("  break-even raw volume %.0f GB/day" % lo)
    g = general_compute(p)
    print("\nGeneral compute, ground-origin: orbit $%.0f/kWh, ground $%.2f/kWh, ratio %.0f" % (g["orbit"], g["ground"], g["ratio"]))
    for price in (7000, 1500, 200):
        print("  launch alone at $%d/kg: $%.2f/kWh" % (price, launch_only_kwh(price)))
    print("  launch price at which launch alone equals ground facility and energy ($0.32/kWh): $%.0f/kg" % launch_price_limit(0.32))
    for m in (M1, M2):
        print("\nSENSITIVITY, %s, net $M/yr against bought contacts" % m.name)
        for k, vals in dict(raw_gb_day=(100, 300, 1000, 1500, 3000), dl_cost_gb=(0.5, 2, 8.3, 20),
                            false_discard=(0.0, 0.03, 0.10), value_gb=(20, 200, 2000)).items():
            print("  %-14s" % k, ", ".join("%g: %.2f" % (v, net_annual(replace(m, **{k: v}), p)/1e6) for v in vals))
        for k, vals in dict(hardware=(1e6, 5e6, 15e6), launch=(200, 7000), life=(3, 5, 7)).items():
            print("  %-14s" % k, ", ".join("%g: %.2f" % (v, net_annual(m, replace(p, **{k: v}))/1e6) for v in vals))


if __name__ == "__main__":
    main()
