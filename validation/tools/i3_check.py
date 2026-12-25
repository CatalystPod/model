#!/usr/bin/env python3
"""CP-I3 line balance for two volumes. All hours are planning assumptions, not measurements."""
import csv, math, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parents[2] / "manufacturing"
errors = []
st = list(csv.DictReader(open(ROOT / "stations.csv", newline="", encoding="utf-8")))
pf = list(csv.DictReader(open(ROOT / "pfmea.csv", newline="", encoding="utf-8")))
HOURS, USE = 1700, 0.80          # shift hours a year per station; share usable after absence and stops
print(f"Usable station time: {HOURS} h x {USE} = {HOURS * USE:.0f} h a year, one shift")


def balance(volume, col):
    takt = HOURS * USE / volume
    rows, total = [], 0
    for s in st:
        # person-hours, plus rework, divided by crew = hours the station is occupied
        occ = float(s[col]) * (1 + float(s["rework_pct"]) / 100) / int(s["crew"])
        n = math.ceil(occ / takt - 1e-9)
        rows.append((s["id"], occ, n, occ / takt / n))
        total += occ
    n_all = sum(r[2] for r in rows)
    return takt, rows, total, n_all, total / (n_all * takt)


out = {}
for name, vol in (("Pilot", 6), ("Repeat", 48)):
    for col in ("low_h", "base_h", "high_h"):
        takt, rows, total, n, eff = balance(vol, col)
        people = sum(r[2] * int(s["crew"]) for r, s in zip(rows, st))
        bott = max(rows, key=lambda r: r[1] / r[2])
        out[name, col] = (takt, n, eff, people, bott[0])
        print(f"\n{name} {vol}/year, {col[:-2]} hours: takt {takt:.1f} h, {n} stations, balance {eff:.0%}, "
              f"slowest {bott[0]} at {bott[1] / bott[2]:.1f} h")
        if col == "base_h":
            for r in rows:
                print(f"   {r[0]} occupied {r[1]:5.1f} h  stations {r[2]}  loading {r[3]:.0%}")
person = sum(float(s["base_h"]) * (1 + float(s["rework_pct"]) / 100) for s in st)
print(f"\nBase work content with rework: {person:.0f} person-hours per pod")
for vol in (6, 48):
    print(f"   {vol}/year needs {person * vol:.0f} person-hours, about {person * vol / (HOURS * USE):.1f} full-time people")
flow = sum(r[1] for r in balance(6, "base_h")[1])
print(f"One flexible cell doing every step in turn: {flow:.0f} h per pod against a pilot takt of {HOURS * USE / 6:.0f} h, loading {flow * 6 / (HOURS * USE):.0%}")
print("\nAutomation test in hours, without prices: it pays when hours saved a year exceed yearly cost / labour rate")
for sid, saved in (("ST3", 0.5), ("ST4", 0.2)):
    b = float(next(s for s in st if s["id"] == sid)["base_h"])
    print(f"   {sid}: assumed {saved:.0%} saving gives {b * saved * 6:.0f} h at 6/year and {b * saved * 48:.0f} h at 48/year")
for s in st:
    if not float(s["low_h"]) <= float(s["base_h"]) <= float(s["high_h"]):
        errors.append(f"{s['id']} range out of order")
for r in pf:
    if not all(r.values()):
        errors.append(f"{r['id']} empty field")
    if "quarantine" not in r["reaction"].lower():
        errors.append(f"{r['id']} failed check does not go to quarantine")
    if r["severity"] == "S4" and r["independent_check"] == "no":
        errors.append(f"{r['id']} severe effect without an independent check")
print(f"\nProcess FMEA: {len(pf)} failure modes, {sum(r['severity'] == 'S4' for r in pf)} with severity S4")
for e in errors:
    print("FAIL", e)
print("RESULT:", "FAIL" if errors else "PASS (arithmetic and register rules; assumed hours)")
sys.exit(bool(errors))
