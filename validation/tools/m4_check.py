#!/usr/bin/env python3
"""CP-M4 traceability exercise on synthetic data. Standard library only.

Withdraws a hardware lot and revokes a software release, then lists every affected
serial, site owner and usable fallback. Unknown records count as affected.
"""
import csv, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parents[2] / "supply-chain" / "example"
errors = []


def need(ok, msg):
    if not ok:
        errors.append(msg)


def load(name, key):
    return {r[key]: r for r in csv.DictReader(open(ROOT / name, newline="", encoding="utf-8"))}


inst, rel = load("instances.csv", "serial"), load("releases.csv", "release")


def top(serial):
    while inst[serial]["parent"] != "none":
        serial = inst[serial]["parent"]
    return serial


UNKNOWN = {"", "unknown", "none", "n/a", "?"}


def withdraw_lot(part, lot):
    out = []
    for s, r in inst.items():
        if r["part"] == part and (r["lot"] == lot or r["lot"].strip().lower() in UNKNOWN):
            why = "lot match" if r["lot"] == lot else "lot unknown, treat as affected"
            out.append((s, top(s), r["location"], r["owner"], r["state"], why))
    return out


def fallback(release, bad_component):
    """First older release that is signed, supported and free of the bad component."""
    seen, f = [], rel[release]["fallback"]
    while f != "none":
        r = rel[f]
        ok = r["signature"] == "valid" and r["status"] == "active" and bad_component not in r["components"].split(";")
        if ok:
            return f, seen
        seen.append(f)
        f = r["fallback"]
    return None, seen


def revoke(release, bad_component):
    part = rel[release]["part"]
    bad = {k for k, r in rel.items() if r["part"] == part and bad_component in r["components"].split(";")}
    out = []
    for s, r in inst.items():
        if r["part"] == part and (r["firmware"] in bad or r["firmware"] not in rel):
            fb, rejected = fallback(r["firmware"] if r["firmware"] in rel else release, bad_component)
            out.append((s, r["location"], r["owner"], r["firmware"], fb or "NONE: isolate and hold", rejected))
    return out


print("CASE 1  hardware lot L-PSU-7 withdrawn")
c1 = withdraw_lot("EX-PSU-24", "L-PSU-7")
for row in c1:
    print("  ", *row, sep=" | ")
need({r[0] for r in c1} == {"PSU-0101", "PSU-0103", "PSU-0104", "PSU-0105"}, "case 1 serial list wrong")

print("CASE 2  release FW-2.1 revoked because of libtls 3.1")
c2 = revoke("FW-2.1", "libtls 3.1")
for row in c2:
    print("  ", *row, sep=" | ")
need({r[0] for r in c2} == {"CTL-0001", "CTL-0002", "CTL-0003", "CTL-0004"}, "case 2 serial list wrong")
need(all(r[4] == "FW-1.9" for r in c2), "case 2 accepted a fallback that has the same flaw")
need("FW-2.0" in c2[0][5], "case 2 did not reject signed FW-2.0")

print("CASE 3  release GW-1.4 revoked because of broker 2.0")
c3 = revoke("GW-1.4", "broker 2.0")
for row in c3:
    print("  ", *row, sep=" | ")
need(len(c3) == 1 and c3[0][4].startswith("NONE"), "case 3 used an unsupported but validly signed fallback")

print("CASE 4  incomplete records: a blank lot and an unregistered firmware must count as affected")
inst["PSU-X"] = dict(inst["PSU-0102"], lot="")
inst["CTL-X"] = dict(inst["CTL-0001"], firmware="FW-9.9")
need("PSU-X" in {r[0] for r in withdraw_lot("EX-PSU-24", "L-PSU-7")}, "blank lot dropped from the list")
need("CTL-X" in {r[0] for r in revoke("FW-2.1", "libtls 3.1")}, "unregistered firmware dropped from the list")
print("   both listed" if not errors else "   see failures")

for e in errors:
    print("FAIL", e)
print("RESULT:", "FAIL" if errors else "PASS (synthetic data)")
sys.exit(bool(errors))
