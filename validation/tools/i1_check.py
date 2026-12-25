#!/usr/bin/env python3
"""CP-I1 BOM reconciliation and substitution impact. Synthetic data, standard library only."""
import csv, pathlib, sys
from decimal import Decimal as D

ROOT = pathlib.Path(__file__).resolve().parents[2] / "manufacturing" / "example"
errors = []


def need(ok, msg):
    if not ok:
        errors.append(msg)


def load(name):
    return list(csv.DictReader(open(ROOT / f"{name}.csv", newline="", encoding="utf-8")))


def table(name):
    t = {}
    for r in load(name):
        k = (r["assembly"], r["part"])
        need(k not in t, f"{name} repeats {k}")
        t[k] = (r["revision"], D(r["qty"]), r["unit"])
    return t


ebom, diffs = table("ebom"), load("differences")
for target in ("mbom", "service_bom"):
    bom, used = table(target), set()
    for k in sorted(set(ebom) | set(bom)):
        e, m = ebom.get(k), bom.get(k)
        if e and m:
            need(e[0] == m[0] and e[2] == m[2], f"{target} {k}: revision or unit differs")
        delta = (m[1] if m else D(0)) - (e[1] if e else D(0))
        if delta == 0:
            continue
        rec = [d for d in diffs if d["target"] == target and (d["assembly"], d["part"]) == k]
        need(len(rec) == 1, f"{target} {k}: {len(rec)} records explain a change of {delta}")
        if rec:
            need(D(rec[0]["delta"]) == delta, f"{rec[0]['id']} says {rec[0]['delta']}, BOMs show {delta}")
            need(rec[0]["change"] == ("quantity" if e and m else "add" if m else "remove"), f"{rec[0]['id']} wrong change type")
            used.add(rec[0]["id"])
    idle = {d["id"] for d in diffs if d["target"] == target} - used
    need(not idle, f"{target}: records explain nothing: {idle}")
    print(f"{target:12} {len(bom)} lines, {len(used)} explained differences from {len(ebom)} EBOM lines")

# A part that carries a safety function makes every assembly above it safety relevant.
flag = {r["part"]: r["safety_relevant"] for r in load("ebom")}
for r in load("ebom"):
    if r["safety_relevant"] == "yes" and r["assembly"] in flag:
        need(flag[r["assembly"]] == "yes", f"{r['assembly']} holds safety-relevant {r['part']} but is not marked")
need(flag["EX-HAR-200"] == "yes", "harness must be safety relevant: swapped wires can defeat the trip (PF-06)")

# Effect of a substituted part: every approval on it, on any assembly above it, and on parts that depend on it.
parents = {}
for a, p in ebom:
    parents.setdefault(p, set()).add(a)
for d in load("depends_on"):   # a neighbour sized for a part is reached like a parent
    need(d["reason"], f"{d['from_part']} depends on {d['to_part']} without a reason")
    parents.setdefault(d["to_part"], set()).add(d["from_part"])


def affected(part):
    out, todo = {part}, [part]
    while todo:
        for a in parents.get(todo.pop(), ()):
            if a not in out:
                out.add(a); todo.append(a)
    return out


hit = affected("EX-PSU-24")
void = [a for a in load("approvals") if a["covers"] in hit]
keep = [a for a in load("approvals") if a["covers"] not in hit]
print("\nSubstitution EX-PSU-24 -> EX-PSU-24A suspends until reviewed:")
for a in void:
    print("  ", a["approval"], a["covers"], "|", a["scope"], "|", a["owner"])
print("Not affected:", ", ".join(a["approval"] for a in keep))
need({a["approval"] for a in void} == {"AP-01", "AP-02", "AP-03", "AP-04", "AP-05", "AP-06"}, "substitution impact list wrong")
open_dev = [d["id"] for d in diffs if d["kind"] == "deviation" and d["approval"] != "approved"]
print("Release of this MBOM:", "BLOCKED by " + ", ".join(open_dev) if open_dev else "no open deviation")
need(open_dev, "example should show a blocked release")
for e in errors:
    print("FAIL", e)
print("RESULT:", "FAIL" if errors else "PASS (synthetic data)")
sys.exit(bool(errors))
