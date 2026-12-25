#!/usr/bin/env python3
"""CP-I2 candidate register rules, end-of-life case and counterfeit case. Standard library only."""
import collections, csv, math, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parents[2] / "supply-chain"
errors = []


def need(ok, msg):
    if not ok:
        errors.append(msg)


def load(p):
    return list(csv.DictReader(open(ROOT / p, newline="", encoding="utf-8")))


cand = load("candidates.csv")
by = collections.defaultdict(set)
for c in cand:
    need(all(c.values()), f"{c['id']} empty field")
    need(c["commercial_status"].startswith("No quote obtained"), f"{c['id']} shows a commercial fact without a quote")
    need("approved" not in " ".join(c.values()).lower() and "qualified" not in c["certification_claimed_by_maker"].lower(),
         f"{c['id']} claims approval")
    by[c["class"]].add(c["maker"])
want = {"compute", "rack", "switchgear", "battery", "coolant", "pump", "controller", "enclosure"}
need(set(by) == want, f"classes differ: {set(by) ^ want}")
for k, v in by.items():
    need(len(v) >= 2, f"{k} has one maker and no sole-source record")
print(f"{len(cand)} candidates in {len(by)} classes; quotes held: 0; candidates approved: 0")

stock = load("example/stock.csv")
print("\nCASE A  end-of-life notice for EX-IOM-20 (all inputs are invented)")
build_per_month, service_per_year = 6, 5
months_to_last_order, months_to_requalify, service_years = 6, 14, 5
good = sum(int(s["quantity"]) for s in stock if s["location"] == "Depot" and s["channel"] == "authorised")
production = build_per_month * months_to_requalify
service = service_per_year * service_years
last_buy = max(0, production + service - good)
runs_out = good / build_per_month
print(f"   usable stock {good}, production until alternate is ready {production}, service {service}")
print(f"   last buy = {production} + {service} - {good} = {last_buy} pieces; must be ordered within {months_to_last_order} months")
print(f"   without it, production stops after {runs_out:.1f} months, {months_to_requalify - runs_out:.1f} months before the alternate is ready")
need(last_buy == 69 and math.isclose(runs_out, 40 / 6), "case A arithmetic")

print("\nCASE B  counterfeit suspicion raised on broker lot L-02")
hold = [s for s in stock if s["channel"] != "authorised" or s["certificate"] != "matched"]
for s in hold:
    act = "quarantine" if s["state"] == "good" else "visit, assess safety effect, replace"
    print(f"   {s['lot']} {s['location']:7} {s['quantity']:>3} pcs, channel {s['channel']}, certificate {s['certificate']}: {act}")
need({s["lot"] for s in hold} == {"L-02", "L-04", "L-05"}, "case B lot list")
for e in errors:
    print("FAIL", e)
print("RESULT:", "FAIL" if errors else "PASS (register rules and invented case data)")
sys.exit(bool(errors))
