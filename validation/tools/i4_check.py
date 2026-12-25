#!/usr/bin/env python3
"""CP-I4 acceptance matrix and release rule. Standard library only."""
import csv, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
errors = []


def need(ok, msg):
    if not ok:
        errors.append(msg)


rows = list(csv.DictReader(open(ROOT / "manufacturing/acceptance_matrix.csv", newline="", encoding="utf-8")))
ids = {r["id"] for r in rows}
need(len(ids) == len(rows), "duplicate id")
for r in rows:
    need(all(r.values()), f"{r['id']} empty field")
    need(r["stage"] in ("FAT", "SAT", "review"), f"{r['id']} unknown stage")
    if r["deferred_to"] != "none":
        t = next((x for x in rows if x["id"] == r["deferred_to"]), None)
        need(t is not None and t["stage"] == "SAT", f"{r['id']} deferred to a test that is not on site")
covered = {s for r in rows for s in r["requirement"].split(";")}
reg = ROOT / "safety/requirements.csv"
if reg.exists():
    want = {r["id"] for r in csv.DictReader(open(reg, newline="", encoding="utf-8"))}
    need(want == covered, f"requirements without a test: {sorted(want - covered)}; unknown: {sorted(covered - want)}")
    print(f"{len(want)} safety requirements, {len(covered & want)} covered by {len(rows)} checks")
else:
    print("safety/requirements.csv is not in this checkout; coverage not checked")
print({s: sum(r["stage"] == s for r in rows) for s in ("review", "FAT", "SAT")},
      "| checks with a defined limit:", sum(r["limit_state"] == "Defined" for r in rows))


need(all(r["hold_point"] == ("H3" if r["stage"] != "SAT" else r["hold_point"]) for r in rows), "factory check outside H3")
need({r["hold_point"] for r in rows if r["stage"] == "SAT"} == {"H4a", "H4b"}, "site checks need H4a or H4b")
site = {r["id"]: r["hold_point"] for r in rows}
need(all(site[i] == "H4a" for i in ("AT-22", "AT-23", "AT-25", "AT-26", "AT-27", "AT-29", "AT-34")), "safety check after first energisation")
need(all(site[i] == "H4b" for i in ("AT-24", "AT-28", "AT-38")), "energised test before its hold point")

perf = list(csv.DictReader(open(ROOT / "manufacturing/performance_checks.csv", newline="", encoding="utf-8")))
need(all(all(p.values()) for p in perf), "performance check with an empty field")
REQUIRED = [r["id"] for r in rows if r["stage"] != "SAT"] + [p["id"] for p in perf]
MAY_SIGN = {"quality": {"quality lead"}, "safety": {"functional safety engineer", "independent safety reviewer"}}


def release(tests, deviations, approvals, author, open_limits=(), required=REQUIRED):
    """Return the reasons why a unit may not ship. An empty list means it may.

    approvals: {"quality": (person, job), "safety": (person, job)}
    """
    why = [f"{t} {tests.get(t, 'has no record')}" for t in required if tests.get(t) != "pass"]
    why += [f"{t} has no approved limit" for t in open_limits]
    for d in deviations:
        if d["state"] == "closed":
            continue
        if d["critical"]:
            why.append(f"{d['id']} critical deviation {d['state']}")
        else:
            why += [f"{d['id']} minor deviation without {k}" for k in ("owner", "date", "customer_agreement") if not d.get(k)]
    for role, jobs in MAY_SIGN.items():
        who, job = approvals.get(role) or (None, None)
        if not who:
            why.append(f"no {role} approval")
            continue
        if who == author:
            why.append(f"{role} approval by the author")
        if job not in jobs:
            why.append(f"{role} approval by {job}")
    names = [v[0] for v in approvals.values() if v]
    if len(names) != len(set(names)):
        why.append("one person signed both approvals")
    return why


OK = {"quality": ("person Q", "quality lead"), "safety": ("person S", "functional safety engineer")}
ALL = {i: "pass" for i in REQUIRED}
need(not release(ALL, [], OK, "person A"), "a complete file is refused")
todo = [r["id"] for r in rows if r["stage"] != "SAT" and r["limit_state"] != "Defined"] + [p["id"] for p in perf if p["limit_proposal"] != "none"]
need(release(ALL, [], OK, "person A", todo), "open limits did not block release")
print(f"Today no unit could ship: {len(todo)} of {len(REQUIRED)} factory tests and reviews have no approved limit or input")

print("\nNEGATIVE CASES")
minor = {"id": "NCR-2", "critical": False, "state": "open", "owner": "site lead", "date": "agreed", "customer_agreement": "yes"}
need(not release(ALL, [minor], OK, "person A"), "a complete minor deviation is refused")
for label, args in (
        ("empty test file", ({}, [], OK)),
        ("one review missing (AT-02)", ({k: v for k, v in ALL.items() if k != "AT-02"}, [], OK)),
        ("one person signs twice", (ALL, [], dict(OK, safety=("person Q", "functional safety engineer")))),
        ("sales signs for quality", (ALL, [], dict(OK, quality=("person V", "sales")))),
        ("AI agent signs for safety", (ALL, [], dict(OK, safety=("agent", "AI agent")))),
        ("minor deviation without date", (ALL, [dict(minor, date="")], OK)),
        ("minor deviation without customer agreement", (ALL, [dict(minor, customer_agreement="")], OK))):
    why = release(*args, "person A")
    print(f"  {label:45} BLOCKED: {why[0]}{f' and {len(why) - 1} more' if len(why) > 1 else ''}" if why else f"  {label:45} may ship")
    need(bool(why), f"release passed: {label}")

AFFECTED = {"busbar joint": ["AT-01", "AT-07", "AT-32"]}
print("\nTRACE  serial POD-0009 (synthetic; assumes all limits were approved first)")
tests, ok, dev = dict(ALL), dict(OK), []


def show(step, expect_block):
    why = release(tests, dev, ok, "person A")
    print(f"  {step:58} {'BLOCKED: ' + '; '.join(why) if why else 'may ship'}")
    need(bool(why) == expect_block, f"release rule wrong at: {step}")


tests["AT-32"] = "fail"
dev.append({"id": "NCR-1", "critical": True, "state": "open"})
show("1 joint resistance high, NCR-1 opened, unit in quarantine", True)
for i in AFFECTED["busbar joint"]:
    tests[i] = "not run"
show("2 joint remade; affected tests reset to not run", True)
tests["AT-32"] = "pass"
show("3 only the failed test repeated", True)
for i in AFFECTED["busbar joint"]:
    tests[i] = "pass"
show("4 all affected tests repeated, NCR-1 still open", True)
dev[0]["state"] = "closed"
show("5 cause found, other units checked, NCR-1 closed", False)
ok["safety"] = ("person A", "functional safety engineer")
show("6 variant: the author signs the safety approval", True)
for e in errors:
    print("FAIL", e)
print("RESULT:", "FAIL" if errors else "PASS (plan only, no unit has been built or tested)")
sys.exit(bool(errors))
