"""Reference model for CP-H1. Offline and standard-library only.

Records are append-only. A record's latest *version* recorded on or before
`known_at` is what was believed then; an edge's [valid_from, valid_to) says
when it was true in the world. Correcting history adds a version.
"""
import json
from datetime import datetime, timezone
from pathlib import Path

from . import units

ANY = None
DESIGN, UNIT, PLACE = {"rev"}, {"ser"}, {"pos"}
# type: (from classes, to classes, needs validity interval)
EDGES = {
    "revision_of": (DESIGN, {"dsn"}, False),
    "contains": (DESIGN, DESIGN, False),
    "substitutes": (DESIGN, DESIGN, False),
    "depends_on": (DESIGN, DESIGN, False),
    "instance_of": (UNIT, DESIGN, False),
    "part_of": (PLACE, PLACE, False),
    "specified_by": (PLACE, DESIGN, True),
    "installed_at": (UNIT, PLACE, True),
    "assembled_into": (UNIT, UNIT, True),
    "runs": (UNIT, {"rel"}, True),
    "configured_by": (UNIT, {"cfg"}, True),
    "member_of": (PLACE, {"sys"}, False),
    "connects": (PLACE, PLACE, False),
    "measures": (PLACE, {"pos", "sys"}, False),
    "observed_at": ({"str"}, PLACE, False),
    "performed_on": ({"evt", "tst"}, UNIT, False),
    "satisfies": ({"rev", "pos"}, {"req"}, False),
    "verified_by": ({"req"}, {"tst", "sim"}, False),
    "models": ({"sim"}, {"rev", "ser", "cfg", "rel"}, False),
}
KINDS = {
    "sys": {"power_circuit", "cooling_loop"}, "rel": {"software", "firmware"}, "cfg": {"configuration"},
    "str": {"telemetry_stream"}, "evt": {"build", "maintenance"}, "tst": {"test"}, "sim": {"simulation"},
}
PHYSICAL = {"facility", "container", "module", "rack", "device", "assembly", "pcb", "component", "connector", "cable", "sensor"}
FAR = "9999-12-31T23:59:59Z"


class Finding(tuple):
    """(code, record id, detail)"""
    def __new__(cls, code, rid, detail):
        return tuple.__new__(cls, (code, rid, detail))


def cls_of(ref):
    return "req" if ref.startswith("REQ-") else ref.split(":")[1]


def t(stamp):
    return datetime.fromisoformat(stamp.replace("Z", "+00:00")).astimezone(timezone.utc)


def load(path):
    path = Path(path)
    doc = json.loads(path.read_text())
    if "base" in doc:
        base = json.loads((path.parent / doc["base"]).read_text())
        doc = {**doc, "records": base["records"] + doc["records"]}
    return doc


def current(records, known_at=FAR):
    """Latest version of each record as known at `known_at`; voided edges drop out."""
    out = {}
    for r in records:
        if t(r["recorded_at"]) <= t(known_at) and (r["id"] not in out or r["version"] > out[r["id"]]["version"]):
            out[r["id"]] = r
    return {k: r for k, r in out.items() if not r.get("void")}


def split(cur):
    return ({k: r for k, r in cur.items() if r["record"] == "node"},
            {k: r for k, r in cur.items() if r["record"] == "edge"})


def active(edge, as_of):
    return t(edge.get("valid_from", "0001-01-01T00:00:00Z")) <= t(as_of) < t(edge.get("valid_to", FAR))


def overlap(a, b):
    return t(a["valid_from"]) < t(b.get("valid_to", FAR)) and t(b["valid_from"]) < t(a.get("valid_to", FAR))


def allowed_revisions(edges, revision):
    """The specified revision plus substitutes that carry an approval reference."""
    return {revision} | {e["from"] for e in edges.values()
                         if e["type"] == "substitutes" and e["to"] == revision and e.get("approval")}


def affected_by(records, revision):
    """Revisions whose approval needs a new look when `revision` changes or is substituted.

    Walks up through assemblies and across to dependants, and on from each of
    those. An approval on a substitutes edge does not shorten the list.
    Returns {revision: (reached from, edge type, reason)}.
    """
    nodes, edges = split(current(records))
    if revision not in nodes:
        raise KeyError(revision)
    out, queue = {}, [revision]
    while queue:
        x = queue.pop(0)
        for e in edges.values():
            hit = {"contains": e["from"], "depends_on": e["from"]}.get(e["type"]) if e["to"] == x else None
            if hit and hit != revision and hit not in out:
                out[hit] = (x, e["type"], e.get("reason"))
                queue.append(hit)
    return out


def validate(records):
    out, versions = [], {}
    for r in records:
        versions.setdefault(r["id"], []).append(r)
    for rid, vs in versions.items():
        if [v["version"] for v in vs] != list(range(1, len(vs) + 1)):
            out.append(Finding("VERSION_SEQUENCE", rid, "versions must be 1..n in log order"))
        if any(t(a["recorded_at"]) > t(b["recorded_at"]) for a, b in zip(vs, vs[1:])):
            out.append(Finding("VERSION_SEQUENCE", rid, "recorded_at goes backwards"))
        fixed = ("part_number", "revision", "manufacturer", "serial_number", "digest", "kind", "software_version") \
            if vs[0]["record"] == "node" else ("type", "from", "to")
        for f in fixed:
            if len({json.dumps(v.get(f)) for v in vs}) > 1:
                out.append(Finding("IDENTITY_MUTATED", rid, f"{f} may not change between versions; mint a new id"))

    nodes, edges = split(current(records))
    for n in nodes.values():
        c, nid = cls_of(n["id"]), n["id"]
        if n["kind"] not in KINDS.get(c, PHYSICAL):
            out.append(Finding("KIND_CLASS", nid, f"kind {n['kind']} not allowed for class {c}"))
        for name, q in n.get("properties", {}).items():
            if "unit" not in q:
                out.append(Finding("UNIT_MISSING", nid, name))
            elif q["unit"] not in units.UNITS:
                out.append(Finding("UNIT_UNKNOWN", nid, f"{name}: {q['unit']}"))
        if c == "str" and n.get("unit") not in units.UNITS:
            out.append(Finding("UNIT_UNKNOWN" if n.get("unit") else "UNIT_MISSING", nid, "stream unit"))
        if c == "sim" and n.get("evidence_class") != "simulated":
            out.append(Finding("EVIDENCE_CLASS", nid, "a simulation result is always 'simulated'"))

    for e in edges.values():
        eid, (src, dst, interval) = e["id"], EDGES[e["type"]]
        for end, want in ((e["from"], src), (e["to"], dst)):
            if cls_of(end) not in want:
                out.append(Finding("EDGE_CLASS", eid, f"{e['type']} cannot use {end}"))
            elif cls_of(end) != "req" and end not in nodes:
                out.append(Finding("DANGLING_REF", eid, end))
        if interval and "valid_from" not in e:
            out.append(Finding("INTERVAL", eid, "valid_from required"))
        if "valid_from" in e and "valid_to" in e and t(e["valid_to"]) <= t(e["valid_from"]):
            out.append(Finding("INTERVAL", eid, "empty or reversed interval"))
        if e["type"] == "contains" and "quantity" not in e:
            out.append(Finding("UNIT_MISSING", eid, "BOM line needs a quantity with a unit"))
        if "quantity" in e and e["quantity"].get("unit") not in units.UNITS:
            out.append(Finding("UNIT_UNKNOWN" if e["quantity"].get("unit") else "UNIT_MISSING", eid, "quantity"))
    if any(f[0] in ("EDGE_CLASS", "DANGLING_REF", "INTERVAL") for f in out):
        return out  # later rules assume a well-formed graph

    by = lambda ty: [e for e in edges.values() if e["type"] == ty]
    rev_of = {}
    for e in by("instance_of"):
        if e["from"] in rev_of:
            out.append(Finding("MULTIPLE_REVISIONS", e["from"], "one unit has one as-built design revision"))
        rev_of[e["from"]] = e["to"]
    units_seen = {}
    for n in nodes.values():
        if cls_of(n["id"]) == "ser":
            if n["id"] not in rev_of:
                out.append(Finding("ORPHAN_UNIT", n["id"], "no instance_of edge"))
            elif nodes[rev_of[n["id"]]]["kind"] != n["kind"]:
                out.append(Finding("KIND_CLASS", n["id"], "unit kind differs from its design kind"))
            else:
                key = (n["manufacturer"].casefold(), nodes[rev_of[n["id"]]]["part_number"], n["serial_number"].casefold())
                if key in units_seen:
                    out.append(Finding("DUPLICATE_SERIAL", n["id"], f"same maker, part and serial as {units_seen[key]}"))
                units_seen.setdefault(key, n["id"])

    # Exclusive occupancy. Installing and assembling compete for the same unit.
    def exclusive(es, key, code):
        groups = {}
        for e in es:
            groups.setdefault(key(e), []).append(e)
        for k, g in groups.items():
            g.sort(key=lambda e: t(e["valid_from"]))
            for i, a in enumerate(g):
                for b in g[i + 1:]:
                    if overlap(a, b):
                        out.append(Finding(code, b["id"], f"overlaps {a['id']} on {k}"))
    exclusive(by("installed_at") + by("assembled_into"), lambda e: e["from"], "UNIT_OVERLAP")
    exclusive(by("installed_at"), lambda e: e["to"], "POSITION_OVERLAP")
    exclusive(by("assembled_into"), lambda e: (e["to"], e.get("slot")), "POSITION_OVERLAP")
    exclusive(by("runs"), lambda e: (e["from"], e.get("slot")), "SOFTWARE_OVERLAP")
    exclusive(by("configured_by"), lambda e: e["from"], "SOFTWARE_OVERLAP")
    exclusive(by("specified_by"), lambda e: e["from"], "SPEC_OVERLAP")

    for ty in ("contains", "part_of", "assembled_into"):
        nxt = {}
        for e in by(ty):
            nxt.setdefault(e["from"], []).append(e["to"])
        done, stack = set(), set()

        def walk(n):
            if n in stack:
                return True
            if n in done:
                return False
            stack.add(n)
            hit = any(walk(m) for m in nxt.get(n, []))
            stack.discard(n)
            done.add(n)
            return hit
        if any(walk(n) for n in list(nxt)):
            out.append(Finding("CYCLE", ty, "containment must be acyclic"))
    parents = {}
    for e in by("part_of"):
        if e["from"] in parents:
            out.append(Finding("MULTIPLE_PARENTS", e["from"], "a position has one parent"))
        parents[e["from"]] = e["to"]

    for e in by("depends_on"):
        if not e.get("reason", "").strip():
            out.append(Finding("REASON_MISSING", e["id"], "say why the part depends on the other"))

    for e in by("installed_at"):
        for s in by("specified_by"):
            if s["from"] == e["to"] and overlap(s, e) and rev_of.get(e["from"]) not in allowed_revisions(edges, s["to"]):
                out.append(Finding("UNAPPROVED_SUBSTITUTION", e["id"], f"{rev_of.get(e['from'])} at a position specifying {s['to']}"))
    for e in by("runs"):
        if rev_of.get(e["from"]) not in nodes[e["to"]]["compatible_revisions"]:
            out.append(Finding("INCOMPATIBLE_RELEASE", e["id"], f"{e['to']} not listed for {rev_of.get(e['from'])}"))
    for n in nodes.values():
        if cls_of(n["id"]) == "sim":
            if not any(e["type"] == "models" and e["from"] == n["id"] for e in edges.values()):
                out.append(Finding("UNTRACED_MODEL", n["id"], "simulation has no models edge"))
            tied = {e["from"] for e in by("verified_by") if e["to"] == n["id"]}
            physical = {e["to"] for e in by("verified_by") if e["from"] in tied and cls_of(e["to"]) == "tst"
                        and nodes[e["to"]]["evidence_class"] == "observed" and nodes[e["to"]]["outcome"] == "pass"}
            if n["correlation"] == "correlated" and not physical:
                out.append(Finding("FALSE_CORRELATION", n["id"], "no passing observed test shares a requirement"))
    return out


def snapshot(records, root, as_of, known_at=FAR):
    """What GET /twin/{id}?asOf&knownAt returns: the subtree at `root`."""
    nodes, edges = split(current(records, known_at))
    if root not in nodes:
        raise KeyError(root)
    live = [e for e in edges.values() if active(e, as_of)]

    def one(ty, frm):
        return next((e["to"] for e in live if e["type"] == ty and e["from"] == frm), None)

    def unit(uid):
        n = nodes[uid]
        parts = [{"slot": e.get("slot"), **unit(e["from"])} for e in live if e["type"] == "assembled_into" and e["to"] == uid]
        return {"unit": uid, "manufacturer": n["manufacturer"], "serial_number": n["serial_number"], "as_built": one("instance_of", uid),
                "software": {e.get("slot", "main"): e["to"] for e in live if e["type"] == "runs" and e["from"] == uid},
                "configuration": one("configured_by", uid), "parts": sorted(parts, key=lambda p: p["unit"])}

    def place(pid):
        occ = next((e["from"] for e in live if e["type"] == "installed_at" and e["to"] == pid), None)
        kids = sorted(e["from"] for e in live if e["type"] == "part_of" and e["to"] == pid)
        return {"position": pid, "kind": nodes[pid]["kind"], "specified": one("specified_by", pid),
                "installed": unit(occ) if occ else None, "children": [place(k) for k in kids]}
    body = place(root) if cls_of(root) == "pos" else unit(root) if cls_of(root) == "ser" else nodes[root]
    return {"id": root, "as_of": as_of, "known_at": known_at, "view": body}


def occupant(records, position, at, known_at=FAR):
    _, edges = split(current(records, known_at))
    return next((e["from"] for e in edges.values() if e["type"] == "installed_at" and e["to"] == position and active(e, at)), None)


def locate(records, unit, at, known_at=FAR):
    """Follow assembled_into upward to the installed position, so parts move with their parent."""
    _, edges = split(current(records, known_at))
    path = []
    while True:
        up = next((e for e in edges.values() if e["type"] in ("assembled_into", "installed_at") and e["from"] == unit and active(e, at)), None)
        if up is None:
            return {"position": None, "via": path}
        if up["type"] == "installed_at":
            return {"position": up["to"], "via": path}
        path.append({"unit": up["to"], "slot": up.get("slot")})
        unit = up["to"]


def requirement_to_telemetry(records, req, at):
    """req <- satisfies - position <- observed_at - stream, joined to the serial installed at `at`."""
    nodes, edges = split(current(records))
    rows = []
    for s in edges.values():
        if s["type"] == "satisfies" and s["to"] == req and cls_of(s["from"]) == "pos":
            for o in edges.values():
                if o["type"] == "observed_at" and o["to"] == s["from"]:
                    st = nodes[o["from"]]
                    uid = occupant(records, s["from"], at)
                    rows.append({"requirement": req, "position": s["from"], "stream": st["id"], "signal": st["signal"], "unit": st["unit"],
                                 "serial": uid, "as_built": next((e["to"] for e in edges.values() if e["type"] == "instance_of" and e["from"] == uid), None),
                                 "tests": sorted(e["to"] for e in edges.values() if e["type"] == "verified_by" and e["from"] == req)})
    return rows


def flatten(view, out=None):
    out = {} if out is None else out
    u = view.get("installed")
    out[view["position"]] = None if u is None else {k: u[k] for k in ("unit", "as_built", "software", "configuration", "parts")}
    for c in view.get("children", []):
        flatten(c, out)
    return out


def diff(records, root, t0, t1, known_at=FAR):
    a, b = (flatten(snapshot(records, root, x, known_at)["view"]) for x in (t0, t1))
    return [{"position": p, "before": a.get(p), "after": b.get(p)} for p in sorted(a.keys() | b.keys()) if a.get(p) != b.get(p)]
