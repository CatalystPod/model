#!/usr/bin/env python3
"""CP-N3 restore order, timing, and command-replay gate. Planning model, standard library only."""
import csv, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parents[2] / "operations"
errors = []


def need(ok, msg):
    if not ok:
        errors.append(msg)


rows = {r["id"]: r for r in csv.DictReader(open(ROOT / "recovery_services.csv", newline="", encoding="utf-8"))}
for r in rows.values():
    need(all(r.values()), f"{r['id']} empty field")


def finish(i, col, extra=None):
    r = rows[i]
    deps = [] if r["depends_on"] == "none" else r["depends_on"].split(";")
    return max([finish(d, col, extra) for d in deps] + [0]) + float(r[col]) + (extra or {}).get(i, 0)


def report(title, extra=None):
    print("\n" + title)
    late = []
    for i, r in rows.items():
        lo, ba, hi = (finish(i, f"restore_{c}_h", extra) for c in ("low", "base", "high"))
        flag = "ok" if ba <= float(r["target_restore_h"]) else "LATE"
        if flag == "LATE":
            late.append(i)
        print(f"  {i} {r['service'][:44]:45} target {float(r['target_restore_h']):4.0f} h  "
              f"low {lo:5.1f}  base {ba:5.1f}  high {hi:5.1f}  {flag}")
    return late


base = report("A. Clean restore, everything available (hours after a person with access is on site)")
report("B. Key share missing: second custodian needs 12 h to reach the vault", {"RS-02": 12})
report("C. Newest platform backup corrupt: hash check fails, older copy used", {"RS-08": 6})
ORDER = [("RS-05", "RS-06"), ("RS-06", "RS-07"), ("RS-07", "RS-08"), ("RS-08", "RS-10"), ("RS-08", "RS-11")]  # flowchart in N3.md
for a, b in ORDER:
    need(a in rows[b]["depends_on"].split(";"), f"{b} does not wait for {a} as the restore order says")
print("\nLate in the base case:", ", ".join(base) or "none")


# --- replay gate -----------------------------------------------------------
def accept(cmd, site):
    """A restored or reconnected site accepts a command only after local verification."""
    if not site["protection_tested"]:
        return False, "protection not tested"
    if not site["readings_checked_by_hand"]:
        return False, "readings not checked locally"
    if not site["inventory_reconciled"]:
        return False, "inventory not reconciled"
    if not site["pic_release"]:
        return False, "local PIC has not released remote requests"
    if cmd["epoch"] != site["epoch"]:
        return False, "issued before the restore"
    if cmd["seq"] <= site["last_seq"]:
        return False, "already used sequence"
    if cmd["key"] in site["revoked"]:
        return False, "revoked key"
    return True, "to the broker for limit check"


print("\nD. Commands after a restore (epoch 8)")
closed = dict(protection_tested=False, readings_checked_by_hand=False, inventory_reconciled=False, pic_release=False,
              epoch=8, last_seq=0, revoked={"fleet-old"})
steps = [("nothing verified", {}), ("protection tested", {"protection_tested": True}),
         ("readings checked by hand", {"readings_checked_by_hand": True}),
         ("inventory reconciled", {"inventory_reconciled": True}), ("PIC releases remote requests", {"pic_release": True})]
new = dict(epoch=8, seq=1, key="fleet-new")
for n, (label, change) in enumerate(steps):
    closed.update(change)
    ok, why = accept(new, closed)
    print(f"  {label:32} new request: {'accept' if ok else 'refuse'} ({why})")
    need(ok == (n == len(steps) - 1), f"gate wrong at {label}")
closed["last_seq"] = 1  # the first request has now been used
for label, c in (("queued before the outage", dict(epoch=7, seq=941, key="fleet-new")),
                 ("signed with the revoked key", dict(epoch=8, seq=2, key="fleet-old")),
                 ("same sequence again", dict(epoch=8, seq=1, key="fleet-new"))):
    ok, why = accept(c, closed)
    print(f"  {label:32} {'accept' if ok else 'refuse'} ({why})")
    need(not ok, f"accepted: {label}")
for e in errors:
    print("FAIL", e)
print("RESULT:", "FAIL" if errors else "PASS (assumed durations; no restore has been performed)")
sys.exit(bool(errors))
