#!/usr/bin/env python3
"""CP-M3 zone and conduit checks: a deny-by-default model run against security/cases.csv.

This tests the written policy. It does not test any device or network.
"""
import csv, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parents[2] / "security"
errors = []


def need(ok, msg):
    if not ok:
        errors.append(msg)


def load(name):
    rows = list(csv.DictReader(open(ROOT / name, newline="", encoding="utf-8")))
    for r in rows:
        need(all(r.values()), f"{name}: empty field in {r['id']}")
    return rows


zones, conduits, cases = load("zones.csv"), load("conduits.csv"), load("cases.csv")
ON_SITE = {"C03", "C04", "C17", "C20"}       # conduits where a person must be on site
SERVICES = {"fleet-service", "advisory-service", "platform-service", "tenant"}
PERMIT = {"supplier-engineer", "controls-engineer"}
PLANT = {"request-setpoint", "request-trip", "request-load-reduction", "load-logic"}


def plant_request(action):
    return action == "forward-request" or action in PLANT


def decide(q):
    """Return (allowed, reason). Anything not matched is denied."""
    hit = [c for c in conduits if (c["from_zone"], c["to_zone"]) == (q["from_zone"], q["to_zone"])]
    if not hit:
        return False, "no conduit"
    hit = [c for c in hit if q["role"] in c["roles"].split(";")]
    if not hit:
        return False, "role not on this conduit"
    hit = [c for c in hit if q["action"] in c["actions"].split(";")]
    if not hit:
        return False, "action not granted to role"
    if plant_request(q["action"]) and q["origin"] != "person":
        return False, "origin is not a named person"
    if q["credential"] != "valid":
        return False, f"credential {q['credential']}"
    if q["site"] != q["target_site"]:
        return False, "wrong site"
    if q["sequence"] != "fresh":
        return False, "replayed or out of sequence"
    if q["wan"] == "down" and hit[0]["works_without_wan"] == "no":
        return False, "needs WAN"
    if q["role"] in PERMIT and q["permit"] != "yes":
        return False, "no open permit"
    if hit[0]["id"] in ON_SITE and q["presence"] != "yes":
        return False, "person not on site"
    return True, hit[0]["id"]


ids = {z["id"] for z in zones}
for c in conduits:
    need({c["from_zone"], c["to_zone"]} <= ids, f"{c['id']} unknown zone")
    need(c["to_zone"] != "Z0", f"{c['id']} enters the protection zone")
    need(not (c["from_zone"] in ("Z4", "Z8", "Z9", "Z10") and c["to_zone"] in ("Z0", "Z1", "Z3")),
         f"{c['id']} gives an untrusted zone a direct plant or BMC path")
    need(not {"reset-trip", "bypass-safeguard", "close-source"} & set(c["actions"].split(";")),
         f"{c['id']} grants an action CP-M1 denies")

# Reachability: a chain of conduits must not let a tenant pass anything toward the plant.
reach, todo = {"Z4"}, ["Z4"]
while todo:
    z = todo.pop()
    for c in conduits:
        if c["from_zone"] == z and c["to_zone"] not in reach:
            reach.add(c["to_zone"]); todo.append(c["to_zone"])
print("Zones reachable from the tenant zone by any chain of conduits:", ", ".join(sorted(reach)))
need(not reach & {"Z0", "Z1", "Z2", "Z3"}, f"tenant chain reaches plant or hardware management zones: {reach}")

for c in conduits:  # an unattended path to the plant may only move it to the safe side
    if c["to_zone"] == "Z1" and c["id"] not in ON_SITE:
        need(set(c["actions"].split(";")) <= {"request-load-reduction", "request-trip"}, f"{c['id']} is unattended and not protective")
print("Not modelled: two-custodian presence, C05 approvals, session limits, rate limits")

for c in conduits:  # no automated role may start a plant request on any conduit
    if any(plant_request(a) for a in c["actions"].split(";")):
        need(not SERVICES & set(c["roles"].split(";")), f"{c['id']} lets a service start a plant request")

# Whole chain Z8 > Z7 > Z2 > Z1: the origin travels with the request.
base = dict(site="A", target_site="A", credential="valid", wan="up", permit="none", presence="no", sequence="fresh")
for role, origin in (("remote-operator", "person"), ("fleet-operator", "person"), ("fleet-service", "service")):
    for action in ("request-load-reduction", "request-trip", "request-setpoint"):
        hops = [("Z8", "Z7", role, action), ("Z7", "Z2", "site-gateway", "forward-request"), ("Z2", "Z1", "local-broker", action)]
        res = [decide(dict(base, from_zone=f, to_zone=t, role=r, action=a, origin=origin)) for f, t, r, a in hops]
        through = all(ok for ok, _ in res)
        print(f"chain {role:15} {action:23} {'reaches Z1' if through else 'stopped: ' + next(w for ok, w in res if not ok)}")
        need(not (through and origin != "person"), f"chain lets {role} send {action} to the plant")
        if origin != "person":  # each later hop must refuse on its own, even if the first one fails
            need(not any(ok for ok, _ in res), f"a hop accepts {action} started by {role}")
        need(not (through and action == "request-setpoint"), "remote setpoint reaches an unattended plant")

for q in cases:
    ok, why = decide(q)
    good = ok == (q["expect"] == "allow")
    need(good, f"{q['id']} expected {q['expect']} but policy says {ok} ({why})")
    need(why == q["expect_reason"], f"{q['id']} expected reason {q['expect_reason']} but got {why}")
    print(f"{q['id']} {'allow' if ok else 'deny ':5} {why:34} {q['description']}")
for e in errors:
    print("FAIL", e)
print("RESULT:", "FAIL" if errors else "PASS (policy text only, no device tested)")
sys.exit(bool(errors))
