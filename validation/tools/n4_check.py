#!/usr/bin/env python3
"""CP-N4 disposition trace, closure rule and quantity balance. Synthetic data, standard library only."""
import csv, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parents[2] / "operations" / "example"
errors = []


def need(ok, msg):
    if not ok:
        errors.append(msg)


def load(name):
    return list(csv.DictReader(open(ROOT / name, newline="", encoding="utf-8")))


NEED = {"server": ["retired", "credential-revoked", "old-credential-refused", "media-removed", "received", "treated"],
        "battery": ["retired", "credential-revoked", "old-credential-refused", "received", "treated"],
        "fluid": ["drained", "sampled", "received", "treated"],
        "media": []}
CHILD = {"SRV-0501": ["M-1", "M-2"]}


def balance(kind, mine):
    """Quantity problems, read from the records. A missing figure is a problem too."""
    by = {e["event"]: e for e in mine}
    num = lambda e: [float(x) for x in re.findall(r"\d+\.\d+", by[e]["note"])] if e in by else []
    if kind in ("server", "battery"):
        came, out = num("received"), num("treated")
        if not came or not out:
            return ["quantity not recorded"]
        return [] if abs(came[0] - sum(out)) < 0.5 else [f"{came[0] - sum(out):.1f} kg unexplained"]
    if kind == "fluid":
        if not num("drained") or not {"sampled", "received"} <= set(by):
            return ["quantity not recorded"]
        q = {e: float(by[e]["quantity"]) for e in ("drained", "sampled", "received")}
        out = []
        if num("drained")[0] != q["drained"]:
            out.append(f"{num('drained')[0] - q['drained']:.1f} L not drained and unexplained")
        if q["drained"] != q["sampled"] + q["received"]:
            out.append("tank balance does not close")
        return out
    return []


def reasons(item, ev, active=()):
    """Why the record of an item must stay open. Empty means it may close."""
    mine = [e for e in ev if e["item"] == item]
    if not mine:
        return ["no record at all"]
    kind, done, why = mine[0]["kind"], {e["event"] for e in mine}, []
    why += [f"no {n}" for n in NEED[kind] if n not in done]
    why += [f"receipt missing for {e['event']}" for e in mine if e["receipt"] in ("", "missing")]
    why += balance(kind, mine)
    if kind == "media" and not done & {"sanitized", "destroyed"}:
        why.append("media not sanitized or destroyed")
    if item in active:
        why.append("credential still active")
    holder = mine[0]["from_custodian"]
    for e in mine:
        if e["from_custodian"] != holder:
            why.append(f"custody gap at step {e['step']}")
        holder = e["to_custodian"]
    for c in CHILD.get(item, ()):
        why += [f"{c}: {w}" for w in reasons(c, ev, active)]
    return why


ev = load("disposition.csv")
items = ["SRV-0501", "BAT-0701", "FLD-0901"]
print("A. FINAL STATE")
for i in items:
    w = reasons(i, ev)
    print(f"  {i}: {'OPEN: ' + '; '.join(w) if w else 'may close'}")
need(not reasons("SRV-0501", ev) and not reasons("BAT-0701", ev), "complete records do not close")
need(reasons("FLD-0901", ev) == ["receipt missing for treated", "10.0 L not drained and unexplained"], "fluid lot reasons wrong")

print("\nB. NEGATIVE CASES")
w = reasons("SRV-0501", ev, active={"SRV-0501"})
print("  server with an active BMC credential:", "; ".join(w))
need(w == ["credential still active"], "active credential closed")
w = reasons("SRV-0501", [e for e in ev if e["step"] != "5"])
print("  drive M-2 has no record:", "; ".join(w) if w else "may close")
need(w == ["M-2: no record at all"], "lost drive closed")
w = reasons("BAT-0701", [e for e in ev if e["step"] != "11"])
print("  battery without a receiving record:", "; ".join(w))
need("no received" in w, "battery closed without receipt")
fixed = [dict(e, receipt="R-204") if e["step"] == "16" else e for e in ev]
w = reasons("FLD-0901", fixed)
print("  fluid lot after its certificate arrives:", "; ".join(w))
need(w == ["10.0 L not drained and unexplained"], "fluid lot closed with litres missing")
w = reasons("SRV-0501", [e for e in ev if e["step"] != "2a"])
print("  server without a test of the old login:", "; ".join(w))
need(w == ["no old-credential-refused"], "server closed without a login test")
short = [dict(e, note=e["note"].replace("45.0", "30.0")) if e["step"] == "8" else e for e in ev]
w = reasons("SRV-0501", short)
print("  server with 15 kg missing at the recycler:", "; ".join(w))
need(w == ["15.0 kg unexplained"], "server closed with mass missing")

print("\nC. QUANTITIES")
for i, step in (("SRV-0501", "8"), ("BAT-0701", "12")):
    e = next(x for x in ev if x["step"] == step)
    parts = [float(x) for x in re.findall(r"\d+\.\d+", e["note"])]
    arrived = float(re.findall(r"\d+\.\d+", next(x for x in ev if x["item"] == i and x["event"] == "received")["note"])[0])
    residue = parts[-1]
    print(f"  {i}: arrived {arrived} kg, outputs {sum(parts)} kg, difference {arrived - sum(parts):.1f} kg, "
          f"sent to recovery {1 - residue / arrived:.0%}")
    need(abs(arrived - sum(parts)) < 0.5, f"{i} mass does not balance")
fl = {e["event"]: e for e in ev if e["item"] == "FLD-0901"}
start = float(re.findall(r"\d+\.\d+", fl["drained"]["note"])[0])
drained, sample, sent = (float(fl[k]["quantity"]) for k in ("drained", "sampled", "received"))
print(f"  FLD-0901: recorded {start} L, drained {drained} L, sample {sample} L, sent {sent} L")
print(f"            tank balance {drained - sample - sent:.1f} L; {start - drained:.1f} L not drained and needs an explanation")
need(drained - sample - sent == 0, "fluid tank balance")

print("\nD. LIFECYCLE COST (invented cost units, not prices)")
total = 0
for c in load("cost.csv"):
    v = {k: float(x) for k, x in c.items() if k != "item"}
    net = v["purchase"] + v["install"] + v["service"] + v["removal"] + v["treatment"] - v["residual_value"]
    end = v["removal"] + v["treatment"] - v["residual_value"]
    total += net
    print(f"  {c['item']}: {net:.0f} units, of which end of life {end:+.0f}")
print(f"  total {total:.0f} units")
need(total == 1649, "cost arithmetic")
for e in errors:
    print("FAIL", e)
print("RESULT:", "FAIL" if errors else "PASS (synthetic data)")
sys.exit(bool(errors))
