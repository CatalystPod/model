#!/usr/bin/env python3
"""CP-M1 register checks and fault-tree cut sets. Standard library only.

Run from any directory: python3 validation/tools/m1_check.py
Exit status 1 means a register rule failed. A pass shows internal consistency only.
"""
import csv, itertools, json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parents[2] / "safety"
errors = []


def need(ok, msg):
    if not ok:
        errors.append(msg)


def load(name):
    with open(ROOT / name, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for n, r in enumerate(rows, 2):
        for k, v in r.items():
            need(v not in (None, ""), f"{name}:{n} empty {k}")
    return rows


def split(s):
    return [x.strip() for x in s.split(";")]


def risk_class(sev, exp):
    if sev == "S4" or (sev == "S3" and exp != "E1"):
        return "H"
    if sev == "S3" or (sev == "S2" and exp in ("E2", "E3")):
        return "M"
    return "L"


# --- fault trees ---------------------------------------------------------
def gates_of(trees, name):
    t = trees[name]
    g = dict(gates_of(trees, t["extends"])) if "extends" in t else {}
    g.update(t["gates"])
    return g


def cut_sets(gates, node="TOP"):
    """Top-down expansion with absorption."""
    if node not in gates:
        return {frozenset([node])}
    op, *kids = gates[node]
    parts = [cut_sets(gates, k) for k in kids]
    if op == "OR":
        sets = set().union(*parts)
    else:
        sets = {frozenset().union(*c) for c in itertools.product(*parts)}
    return {s for s in sets if not any(o < s for o in sets)}


def occurs(gates, true_events, node="TOP"):
    if node not in gates:
        return node in true_events
    op, *kids = gates[node]
    return (all if op == "AND" else any)(occurs(gates, true_events, k) for k in kids)


def brute(gates):
    """Second method: evaluate every event combination, keep the minimal ones."""
    leaves = sorted({k for _, *ks in gates.values() for k in ks if k not in gates})
    found = []
    for n in range(1, len(leaves) + 1):
        for c in itertools.combinations(leaves, n):
            s = frozenset(c)
            if not any(m <= s for m in found) and occurs(gates, s):
                found.append(s)
    return set(found)


def main():
    hz, sg = load("hazards.csv"), load("safeguards.csv")
    sc, au = load("stop_conditions.csv"), load("authority.csv")
    fm, sr = load("fmea.csv"), load("requirements.csv")
    sgs = {r["id"]: r for r in sg}
    hzs, scs = {r["id"] for r in hz}, {r["id"] for r in sc}
    for rows in (hz, sg, sc, fm, sr):
        ids = [r["id"] for r in rows]
        need(len(ids) == len(set(ids)), f"duplicate id in {ids[0]} register")

    for r in hz:
        i = r["id"]
        need(r["initial_class"] == risk_class(r["severity"], r["exposure"]), f"{i} class does not follow the rule")
        need(r["current_residual"] == r["initial_class"], f"{i} takes credit for an unqualified safeguard")
        need(r["stop_condition"] in scs, f"{i} unknown stop condition")
        used = split(r["safeguards"])
        need(all(s in sgs for s in used), f"{i} unknown safeguard")
        engineered = [s for s in used if s in sgs and sgs[s]["kind"] != "procedural"
                      and sgs[s]["independent_of_control_and_network"] == "yes"]
        if r["initial_class"] == "H" and i != "HZ-18":  # lifting: reason in safety/M1.md
            need(engineered, f"{i} class H without an engineered independent safeguard")
    js = json.loads((ROOT / "hazards.json").read_text(encoding="utf-8"))["hazards"]
    need([(j["id"], j["title"], j["severity"], j["class"]) for j in js]
         == [(r["id"], r["hazard"], r["severity"], r["initial_class"]) for r in hz], "hazards.json differs from hazards.csv")
    for r in sg:
        need(r["status"] == "concept-unqualified", f"{r['id']} claims a status without evidence")
        need(any(r["id"] in split(h["safeguards"]) for h in hz), f"{r['id']} is not used")
    for r in fm:
        need(all(h in hzs for h in split(r["hazards"])), f"{r['id']} unknown hazard")
    for r in sr:
        need(all(h in hzs for h in split(r["hazards"])), f"{r['id']} unknown hazard")
        need(r["status"] == "draft", f"{r['id']} is not draft")

    for r in sc:
        need("local PIC" in r["return_authority"], f"{r['id']} return without the local PIC (safety/authority.csv)")

    a = {r["action"]: r for r in au}
    for act in ("Reset a protective trip", "Bypass or inhibit a safeguard",
                "Change a trip setting or safety logic", "Authorise return after a stop"):
        for role in ("remote_operator", "fleet_or_ai", "tenant", "local_controller"):
            need(a[act][role] == "no", f"authority: {role} may '{act}'")
    need(a["Close a breaker or restart plant after a trip"]["remote_operator"] == "request", "remote close")
    for role in ("person_at_hazard", "local_pic", "remote_operator", "supplier", "tenant"):
        need(a["Call stop work"][role] == "may", f"stop work denied to {role}")

    data = json.loads((ROOT / "fault_trees.json").read_text())
    result = {}
    for name in data["trees"]:
        g = gates_of(data["trees"], name)
        leaves = {k for _, *ks in g.values() for k in ks if k not in g}
        need(leaves <= set(data["events"]), f"{name} undescribed event {leaves - set(data['events'])}")
        cs = cut_sets(g)
        need(cs == brute(g), f"{name}: the two cut-set methods disagree")
        result[name] = cs
        print(f"\n{name}: {len(cs)} minimal cut sets; smallest has {min(map(len, cs))} events")
        for s in sorted(cs, key=lambda x: (len(x), sorted(x))):
            print("   ", " + ".join(sorted(s)))
    order = {k: min(map(len, v)) for k, v in result.items()}
    need(frozenset(["REENERGISED_AFTER_TEST", "NOT_EARTHED"]) in result["FT-3"], "FT-3 lost the return of a source after the test")
    need(order["FT-1A"] == 2 and order["FT-1B"] == 3 and order["FT-1C"] == 2
         and order["FT-1D"] == 1 and order["FT-1E"] == 2, f"FT-1 orders changed: {order}")

    print(f"\n{len(hz)} hazards ({sum(r['initial_class'] == 'H' for r in hz)} class H), {len(sg)} safeguards, "
          f"{len(sc)} stop conditions, {len(fm)} failure modes, {len(sr)} requirements")
    for e in errors:
        print("FAIL", e)
    print("RESULT:", "FAIL" if errors else "PASS (consistency only, not a safety approval)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
