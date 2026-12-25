#!/usr/bin/env python3
"""Epics M, I and N: trace every class H hazard across packages, and check document links. Standard library only."""
import csv, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
errors = []


def load(p):
    return list(csv.DictReader(open(ROOT / p, newline="", encoding="utf-8")))


hz, sr = load("safety/hazards.csv"), load("safety/requirements.csv")
at, al = load("manufacturing/acceptance_matrix.csv"), load("operations/alarms.csv")
sg = {r["id"]: r for r in load("safety/safeguards.csv")}
gaps = []
print("hazard  requirements -> checks (alarms)")
for h in (h for h in hz if h["initial_class"] == "H"):
    i = h["id"]
    reqs = [r["id"] for r in sr if i in r["hazards"].split(";")]
    checks = [t["id"] for t in at if set(t["requirement"].split(";")) & set(reqs)]
    alarms = [a["id"] for a in al if i in a["hazards"].split(";")]
    own = set(h["safeguards"].split(";"))
    hit = {s for t in at if t["id"] in checks for s in t["safeguards"].split(";")} & own
    if checks and not hit:
        errors.append(f"{i} is checked, but no check exercises one of its own safeguards")
    if not (h["proof_test_owner"] and h["stop_condition"] and all(sg[s]["proof_test_owner"] for s in h["safeguards"].split(";"))):
        errors.append(f"{i} has no proof-test owner or stop condition")
    if not reqs or not checks:
        gaps.append(i)
    print(f"{i}   {len(reqs)} -> {len(checks):2}  ({', '.join(alarms) or 'none'}){'   GAP: no requirement or check' if not checks else ''}")
for s in sorted(set(sg) - {x for t in at for x in t["safeguards"].split(";")}):
    errors.append(f"{s} is not exercised by any acceptance check")
print("\nClass H hazards without a requirement and acceptance check:", ", ".join(gaps) or "none")
errors += [f"{i} has no requirement or acceptance check" for i in gaps]

n = 0
for d in ("safety", "security", "regulatory", "manufacturing", "supply-chain", "operations", "validation", "decisions"):
    for f in (ROOT / d).rglob("*.md"):
        for link in re.findall(r"\]\(([^)#]+)[^)]*\)", f.read_text(encoding="utf-8")):
            if not link.startswith("http"):
                n += 1
                if not (f.parent / link).exists():
                    errors.append(f"{f.relative_to(ROOT)} broken link {link}")
print(f"{n} local links checked")
for e in errors:
    print("FAIL", e)
print("RESULT:", "FAIL" if errors else "PASS (traceability and links only)")
sys.exit(bool(errors))
