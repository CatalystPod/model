#!/usr/bin/env python3
"""CP-N1 alarm ownership, staffing arithmetic and night-shift walk. Standard library only."""
import csv, math, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
errors = []


def need(ok, msg):
    if not ok:
        errors.append(msg)


def load(p):
    return list(csv.DictReader(open(ROOT / p, newline="", encoding="utf-8")))


al = load("operations/alarms.csv")
for a in al:
    need(all(a.values()), f"{a['id']} empty field")
    need(a["stop_condition"] != "none" or a["priority"] != "critical", f"{a['id']} critical without a stop condition")
    need(a["owner"] != a["backup"], f"{a['id']} owner and backup are the same role")
for name, col in (("safety/hazards.csv", "hazards"), ("safety/stop_conditions.csv", "stop_condition")):
    if (ROOT / name).exists():
        ids = {r["id"] for r in load(name)}
        for a in al:
            need(set(a[col].split(";")) <= ids | {"none"}, f"{a['id']} unknown {col}")
        if col == "hazards":
            miss = ids - {h for a in al for h in a[col].split(";")}
            print("Hazards with no remote alarm (work controls or design only):", ", ".join(sorted(miss)))
if (ROOT / "safety/hazards.csv").exists():
    # The first hazard named by an alarm governs its stop condition.
    gov = {r["id"]: r["stop_condition"] for r in load("safety/hazards.csv")}
    for a in al:
        first = a["hazards"].split(";")[0]
        need(a["stop_condition"] in (gov[first], "none"), f"{a['id']} cites {a['stop_condition']}, {first} needs {gov[first]}")
    # The return table in N1.md must repeat the register word for word.
    text = (ROOT / "operations/N1.md").read_text(encoding="utf-8")
    for r in load("safety/stop_conditions.csv"):
        need(f"| {r['id']} |" in text and r["return_authority"] in text, f"N1.md return table differs from {r['id']}")
print(f"{len(al)} alarms, {sum(a['priority'] == 'critical' for a in al)} critical, all with owner, backup and clock")

print("\nSTAFFING  one seat covered all hours = 168 h a week")
for label, week, share in (("low", 40, .85), ("base", 38, .80), ("high", 36, .72)):
    print(f"   {label:4} contract {week} h, {share:.0%} available after leave, training, sickness: "
          f"{168 / (week * share):.2f} people per seat; two seats {math.ceil(2 * 168 / (week * share))} people")
print("   on-call PIC and backup PIC at the same time, so two of N people are on call each week:")
for n in (4, 6, 8):
    print(f"      {n} trained PICs: each on call one week in {n / 2:g}, {104 / n:.0f} weeks a year")

print("\nWALK  02:10 site silent, duty operator not responding (planned times)")
t, log = 0, []
a = next(x for x in al if x["id"] == "AL-04")
log.append((t, "readings stop; independent protection does not depend on them"))
t += int(a["acknowledge_min"]); log.append((t, "no acknowledgement; alarm moves to the shift lead"))
t += int(a["acknowledge_min"]); log.append((t, "shift lead takes the incident, phones site: no answer"))
t += 5; log.append((t, "local PIC and second person called; if no answer in 10 min, backup PIC"))
arrive = t + 10 + int(a["on_site_min"])
log.append((t + 10, "backup PIC accepts and travels with a second person"))
log.append((arrive, "arrival; PIC takes local control and checks from outside first"))
for m, s in log:
    print(f"   +{m:3} min  {s}")
worst = arrive
need(worst == 85, "walk arithmetic")
print(f"   In this scenario nobody is on site for {worst} min. It is not an upper bound: SR-01 asks the safe state to hold without a time limit.")
for e in errors:
    print("FAIL", e)
print("RESULT:", "FAIL" if errors else "PASS (proposed clocks and assumed staffing)")
sys.exit(bool(errors))
