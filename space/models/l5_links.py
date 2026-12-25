"""CP-L5 screening: X-band link margin and a data-volume budget across missed passes.

SCREENING ONLY. Assumptions L5-Axx are in space/L5.md. Run: python3 space/models/l5_links.py
"""
from dataclasses import dataclass, replace
import math

RE_KM = 6371.0


def slant_km(alt_km, elev_deg):
    e = math.radians(elev_deg)
    r = RE_KM + alt_km
    return math.sqrt(r*r - (RE_KM*math.cos(e))**2) - RE_KM*math.sin(e)


def fspl_db(d_km, f_ghz):
    return 92.45 + 20*math.log10(d_km) + 20*math.log10(f_ghz)


def margin_db(alt_km=550, elev=10, f_ghz=8.2, eirp_dbw=15, gt=32, loss=4, rate_bps=5e8, need=4.5):
    """Eb/N0 margin. eirp, G/T, losses and required Eb/N0 are assumptions L5-A01..A04."""
    cn0 = eirp_dbw - fspl_db(slant_km(alt_km, elev), f_ghz) - loss + gt + 228.6
    return cn0 - 10*math.log10(rate_bps) - need


@dataclass(frozen=True)
class Link:
    gen_gb_day: float = 100.0     # payload data to deliver, after any filtering
    passes_day: int = 6
    pass_min: float = 8.0         # usable minutes
    rate_mbps: float = 500.0
    eff: float = 0.80             # framing, acquisition and retransmission
    store_gb: float = 500.0
    house_gb_day: float = 1.0     # health telemetry, sent first

    @property
    def pass_gb(self):
        return self.rate_mbps*1e6*self.eff*self.pass_min*60/8/1e9

    @property
    def capacity_day(self):
        return self.pass_gb*self.passes_day


def run(link, missed=(), days=5):
    """Event simulation at each pass. `missed` holds pass indices, counted from 0."""
    gap = 1.0/link.passes_day
    per_gap = (link.gen_gb_day + link.house_gb_day)*gap
    backlog = delivered = lost = peak = 0.0
    log = []
    for i in range(days*link.passes_day):
        backlog += per_gap
        if backlog > link.store_gb:
            lost += backlog - link.store_gb
            backlog = link.store_gb
        peak = max(peak, backlog)
        sent = 0.0 if i in missed else min(backlog, link.pass_gb)
        backlog -= sent
        delivered += sent
        log.append((i, i in missed, sent, backlog))
    made = per_gap*days*link.passes_day
    clear = None
    if missed:
        for i, m, s, b in log:
            if i > max(missed) and b < 1e-9:
                clear = i - max(missed)
                break
    return dict(made=made, delivered=delivered, lost=lost, backlog=backlog, peak=peak,
                passes_to_clear=clear, residual=made - delivered - lost - backlog, log=log)


def main():
    print("X-band margin at 550 km, 500 Mb/s:", ", ".join("%d deg %.1f dB" % (e, margin_db(elev=e)) for e in (5, 10, 30, 90)))
    l = Link()
    print("pass volume %.1f GB, daily capacity %.0f GB" % (l.pass_gb, l.capacity_day))
    for g in (50, 100, 130, 200):
        k = replace(l, gen_gb_day=float(g))
        r = run(k, missed=(6, 7), days=10)
        print("  generate %3d GB/day, two missed passes: peak store %6.1f GB, clears after %s passes, lost %.1f, backlog at end %.1f, residual %.1e"
              % (g, r["peak"], r["passes_to_clear"], r["lost"], r["backlog"], r["residual"]))


if __name__ == "__main__":
    main()
