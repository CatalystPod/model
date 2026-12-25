#!/usr/bin/env python3
"""CP-N2 outage model. Standard library only.

No failure rate is used, because none is known for this product. The model gives hours lost PER FAILURE,
and a parameter sweep that shows how common cause compares with independent loss.
"""
import csv, itertools, math, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parents[2] / "operations"
errors = []
rows = list(csv.DictReader(open(ROOT / "outage_inputs.csv", newline="", encoding="utf-8")))
LEAD = {"short": 48, "long": 1344}   # hours: two days, eight weeks (scenarios, not supplier data)


def hours(r, logistics):
    fixed = sum(float(r[k]) for k in ("detect_h", "travel_h", "repair_h", "retest_h"))
    return fixed + logistics


print("A. HOURS PER FAILURE (assumed times)")
print(f"{'item':22}{'loss':>6}{'spare on site':>15}{'48 h lead':>12}{'8 wk lead':>12}   effect")
rank = {}
for r in rows:
    loss = float(r["service_loss"])
    h = {k: hours(r, v) for k, v in LEAD.items()}
    h["spare"] = hours(r, float(r["spare_fetch_h"]))
    eff = "service stops or reduced" if loss else "running without redundancy"
    print(f"{r['item']:22}{loss:6.0%}{h['spare']:15.0f}{h['short']:12.0f}{h['long']:12.0f}   {eff}")
    rank[r["item"]] = {k: (h[k] - h["spare"]) * (loss if loss else 0) for k in LEAD}
    rank[r["item"]]["exposure"] = 0 if loss else h["long"] - h["spare"]
print("\nSpares ranked by full-service hours avoided: per failure, then x installed count (equal rate per piece assumed)")
n = {r["item"]: int(r["installed"]) for r in rows}
for k in LEAD:
    print(f"  {k} lead")
    for i in sorted((i for i in rank if rank[i][k]), key=lambda i: -rank[i][k] * n[i]):
        print(f"     {i:22} {rank[i][k]:7.0f} h per failure   x{n[i]:<3} = {rank[i][k] * n[i]:7.0f}")
if max(rank, key=lambda i: rank[i]["long"] * n[i]) != "Hose and seal set":
    errors.append("spares ranking changed; update N2.md")

print("\nB. TWO REDUNDANT UNITS: independent loss against common cause (sweep, not data)")
print("q = share of time one unit is unavailable; beta = share of that caused by something hitting both")


def both(q, beta):
    qi, qc = (1 - beta) * q, beta * q
    return 1 - (1 - qc) * (1 - qi * qi)


def both_enum(q, beta):
    """Second method: add up all states of unit 1, unit 2 and the common cause."""
    p = 0
    for u1, u2, c in itertools.product((0, 1), repeat=3):
        w = 1
        for x, pr in ((u1, (1 - beta) * q), (u2, (1 - beta) * q), (c, beta * q)):
            w *= pr if x else 1 - pr
        p += w * bool(c or (u1 and u2))
    return p


print(f"{'q':>8}{'beta':>7}{'both down, h/yr':>18}{'times worse than independent':>31}")
for q in (0.01, 0.001):
    for beta in (0, 0.02, 0.10):
        p = both(q, beta)
        if not math.isclose(p, both_enum(q, beta), rel_tol=1e-9):
            errors.append("two methods disagree")
        print(f"{q:8.3f}{beta:7.0%}{p * 8760:18.3f}{p / both(q, 0):31.0f}")

print("\nC. POWER AND COOLING TOGETHER (same q = 0.001 for every unit, beta 2%)")
q, beta = 0.001, 0.02
power = cooling = both(q, beta)
sep = 1 - (1 - power) * (1 - cooling)
for shared in (0, 1e-4, 1e-3):
    tot = 1 - (1 - sep) * (1 - shared)
    print(f"   shared auxiliary supply unavailable {shared:.4f}: service lost {tot * 8760:6.2f} h/yr")
worst = 1 - (1 - sep) * (1 - 1e-3)
if not worst / sep > 10:
    errors.append("shared supply should dominate in this sweep")
fm = list(csv.DictReader(open(ROOT / "maintenance.csv", newline="", encoding="utf-8")))
for r in fm:
    if not all(r.values()):
        errors.append(f"{r['id']} empty field")
print(f"\n{len(fm)} preventive tasks listed")
for e in errors:
    print("FAIL", e)
print("RESULT:", "FAIL" if errors else "PASS (arithmetic on assumed inputs)")
sys.exit(bool(errors))
