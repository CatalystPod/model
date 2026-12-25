"""CP-L2 screening: payload mass, inertia and pointing budgets with maturity growth and margin.

ILLUSTRATIVE ALLOCATIONS, not a design. Assumptions L2-Axx are in space/L2.md.
Run: python3 space/models/l2_budgets.py
"""
import math

# item, basis, current best estimate kg, growth allowance
MASS = [
    ("Compute, memory, storage", "allocation", 8.0, 0.30),
    ("Payload power conversion", "allocation", 3.0, 0.25),
    ("Enclosure and spot shielding", "allocation", 5.0, 0.30),
    ("Solar array share, 1500 W at 60 W/kg", "L-E23", 25.0, 0.20),
    ("Battery share, 1200 Wh at 130 Wh/kg pack", "L-E24", 9.2, 0.20),
    ("Radiator, 1.5 m2 at 6 kg/m2", "allocation", 9.0, 0.30),
    ("Heat pipes and straps", "allocation", 2.0, 0.30),
    ("Harness and mounting", "allocation", 3.0, 0.30),
]
SYSTEM_MARGIN = 0.20

# source, arcsec, kind; bias terms add, random terms combine by root sum square
POINTING = [
    ("Attitude knowledge", 30.0, "random"),
    ("Attitude control error", 60.0, "random"),
    ("Array and radiator flexure", 40.0, "random"),
    ("Fluid or pump disturbance", 15.0, "random"),
    ("Mounting alignment after launch", 50.0, "bias"),
    ("Thermal distortion, compute on to off", 40.0, "bias"),
]
POINTING_LIMIT = 360.0      # arcsec, X-band class antenna with margin; an optical terminal needs far less


def mass():
    cbe = sum(m for _, _, m, _ in MASS)
    pred = sum(m*(1 + g) for _, _, m, g in MASS)
    return dict(cbe=cbe, predicted=pred, allocated=pred*(1 + SYSTEM_MARGIN))


def pointing():
    bias = sum(v for _, v, k in POINTING if k == "bias")
    rnd = math.sqrt(sum(v*v for _, v, k in POINTING if k == "random"))
    return dict(bias=bias, random=rnd, total=bias + rnd, margin=1 - (bias + rnd)/POINTING_LIMIT)


def deployed_inertia(panel_kg, reach_m):
    """Added inertia, kg m2, of two symmetric thin panels hinged at the body: 2*(1/3)*m*L^2."""
    return 2*panel_kg*reach_m**2/3


def main():
    for i, b, m, g in MASS:
        print("  %-42s %-10s %5.1f kg  +%2.0f%%  %5.1f kg" % (i, b, m, g*100, m*(1 + g)))
    print({k: round(v, 1) for k, v in mass().items()})
    print({k: round(v, 2) for k, v in pointing().items()})
    print("deployed array inertia, 12.5 kg per wing:", {r: round(deployed_inertia(12.5, r), 1) for r in (1.0, 2.0, 3.0)})


if __name__ == "__main__":
    main()
