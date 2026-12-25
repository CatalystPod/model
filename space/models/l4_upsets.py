"""CP-L4 screening: upset accumulation under error correction, functional interrupts and dose margin.

SCREENING ONLY. Rates are placeholders except where an evidence ID is given (space/L4.md).
Run: python3 space/models/l4_upsets.py
"""
import math

DAY = 86400.0


def raw_upsets_day(gbytes, rate_bit_day):
    return gbytes*8e9*rate_bit_day


def double_error_day(gbytes, rate_bit_day, scrub_s, word=72):
    """Uncorrectable words per day from two independent upsets in one word between scrubs.
    Ignores multi-bit upsets from one particle, so it is a LOWER bound."""
    words = gbytes*8e9/64
    mu = word*rate_bit_day*scrub_s/DAY
    p2 = -math.expm1(-mu) - mu*math.exp(-mu) if mu > 1e-4 else mu*mu/2
    return words*p2*DAY/scrub_s


def interrupts_year(dose_rad_year, rad_per_event):
    """Functional interrupts per year from a dose-equivalent proton cross-section."""
    return dose_rad_year/rad_per_event


def outage_h_year(n_events, detect_s, recover_s):
    return n_events*(detect_s + recover_s)/3600


def dose_margin(capability_krad, rad_year, years):
    return capability_krad*1e3/(rad_year*years)


def main():
    print("MEMORY, 64 GB, placeholder rates")
    for rate in (1e-10, 1e-8, 1e-7):
        print("  %.0e upsets/bit-day: %8.1f raw/day; uncorrectable/day, lower bound:" % (rate, raw_upsets_day(64, rate)),
              ", ".join("scrub %gh %.1e" % (h, double_error_day(64, rate, h*3600)) for h in (0.25, 1, 24)))
    print("HOST INTERRUPTS from L-E15 proton data")
    for d in (150, 1383, 2133):
        n = interrupts_year(d, 450) + interrupts_year(d, 400)
        print("  %5d rad/yr: %.1f per year; outage %.2f h/yr with watchdog recovery, %.0f h/yr if ground must act" % (
            d, n, outage_h_year(n, 60, 600), outage_h_year(n, 6*3600, 6*3600)))
    print("DOSE MARGIN, five years: capability / expected (2 or more is a common planning target, not a pass)")
    for name, k in (("memory irregularity onset, 2 krad", 2), ("commercial part, 5 krad", 5), ("radiation-tolerant part, 100 krad", 100)):
        print("  %-38s" % name, ", ".join("%d rad/yr -> %.1f" % (d, dose_margin(k, d, 5)) for d in (150, 1383, 2133)))


if __name__ == "__main__":
    main()
