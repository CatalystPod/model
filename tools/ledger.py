"""Load and check the requirements ledger, interfaces and risk register.

Findings are (severity, code, subject, message). Only errors fail the build.
"""
import datetime
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

CODES = {
    "L000": "Record does not match the schema",
    "L001": "Duplicate identifier",
    "L002": "Reference to a record, source, component or environment that does not exist",
    "L010": "Orphan verification: it verifies nothing",
    "L011": "Stale revision: the reference names a superseded revision",
    "L012": "Self-approval: the reviewer is the author",
    "L013": "Accepted or verified without a counted independent review at the current revision",
    "L014": "Verified without a reviewed pass by the stated method, or with contrary evidence, at the current revision",
    "L015": "Accepted or verified while the threshold is open",
    "L016": "Revision above 1 without a matching change record",
    "L017": "Change record omits an affected dependent",
    "L018": "Safety record accepted without an independent human safety reviewer",
    "L019": "Evidence kind is too weak for the method it claims",
    "L020": "Held without a reason",
    "L021": "Rejected at the current revision but still accepted or verified",
    "L022": "Safety requirement not linked to a published hazard (warning until accepted)",
    "L023": "Accepted or verified while resting on an unsettled or circular dependency",
    "L024": "Reviewer has the same role as the owner, so is not from another discipline",
    "L025": "Accepted or verified on a source nobody has opened",
    "L026": "Superseded without naming the successor",
    "L027": "Review date is not a real past date",
    "L028": "Accepted without a specialist review that the requirement names",
}
DONE = {"accepted", "verified"}
SAFETY_ROLES = {"independent safety engineering", "functional safety", "fire protection engineering"}
UNOPENED = {"not-accessible", "cited-unread", "search-excerpt"}


def norm(text):
    return " ".join(str(text).casefold().split())


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def load_context(root=ROOT):
    """Known identifiers that ledger records may refer to."""
    components = load_json(root / "architecture/components.json")
    sources = load_json(root / "research/sources.json")["sources"]
    claims = load_json(root / "research/claims.json")["claims"]
    hazard_file = root / "safety/hazards.json"
    hazards = None
    if hazard_file.exists():
        data = load_json(hazard_file)
        rows = data["hazards"] if isinstance(data, dict) else data
        hazards = {row["id"] for row in rows}
    return {
        "components": {c["id"] for c in components["components"]},
        "environments": {e["id"] for e in components["environments"]},
        "sources": {s["id"] for s in sources} | {c["id"] for c in claims},
        "hazards": hazards,
        "unopened": {s["id"] for s in sources if s["access"] in UNOPENED},
    }


def split_ref(ref):
    ident, rev = ref.rsplit("@", 1)
    return ident, int(rev)


def schema_findings(document, root=ROOT):
    try:
        import jsonschema
    except ImportError:
        return [("error", "L000", "-", "jsonschema is not installed, so records cannot be checked: pip install jsonschema")]
    schema = load_json(root / "requirements/schema/ledger.schema.json")
    out = []
    for err in jsonschema.Draft202012Validator(schema).iter_errors(document):
        path = list(err.absolute_path)
        subject = "/".join(map(str, path)) or "-"
        if len(path) > 1 and path[0] == "records":
            subject = document["records"][path[1]].get("id", subject)
        out.append(("error", "L000", subject, err.message[:200]))
    return out


def check_records(records, context):
    findings = []

    def add(code, subject, message, severity="error"):
        findings.append((severity, code, subject, message))

    seen = set()
    for r in records:
        if r["id"] in seen:
            add("L001", r["id"], "identifier used more than once")
        seen.add(r["id"])

    reqs = {r["id"]: r for r in records if r["type"] == "requirement"}
    vers = {r["id"]: r for r in records if r["type"] == "verification"}
    reviews = [r for r in records if r["type"] == "review"]
    changes = [r for r in records if r["type"] == "change"]
    revisioned = {**reqs, **vers}

    def check_ref(owner, ref):
        ident, rev = split_ref(ref)
        target = revisioned.get(ident)
        if target is None or rev > target["rev"]:
            add("L002", owner, f"{ref} does not exist")
        elif rev < target["rev"]:
            add("L011", owner, f"{ref} is stale; current revision is {target['rev']}")

    def check_counted(record):
        """Reviews that may count toward acceptance of this exact revision."""
        ref = f"{record['id']}@{record['rev']}"
        return [v for v in reviews if v["subject"] == ref and v["reviewer_kind"] == "human"
                and norm(v["reviewer"]) != norm(record["author"])
                and norm(v["reviewer_role"]) != norm(record.get("owner_role", ""))]

    for v in reviews:
        ident, rev = split_ref(v["subject"])
        target = revisioned.get(ident)
        if target is None or rev > target["rev"]:
            add("L002", v["id"], f"{v['subject']} does not exist")
        elif rev == target["rev"] and norm(v["reviewer"]) == norm(target["author"]):
            add("L012", v["id"], f"{v['reviewer']} wrote {v['subject']} and cannot review it")
        elif rev == target["rev"] and norm(v["reviewer_role"]) == norm(target.get("owner_role", "")):
            add("L024", v["id"], f"{v['reviewer_role']} also owns {v['subject']}")
        try:
            if datetime.date.fromisoformat(v["date"]) > datetime.date.today() + datetime.timedelta(days=1):
                add("L027", v["id"], f"{v['date']} is in the future")
        except ValueError:
            add("L027", v["id"], f"{v['date']} is not a date")

    for r in reqs.values():
        for ref in r["depends_on"]:
            check_ref(r["id"], ref)
        for key, known in (("components", "components"), ("environments", "environments")):
            for ident in r[key]:
                if ident not in context[known]:
                    add("L002", r["id"], f"unknown {known[:-1]} {ident}")
        for src in r["sources"]:
            if not src.startswith("ISSUE-") and src not in context["sources"]:
                add("L002", r["id"], f"unknown source {src}")
        for haz in r["hazards"]:
            if context["hazards"] is None:
                add("L022", r["id"], f"{haz} awaits safety/hazards.json (#5)",
                    "error" if r["status"] in DONE else "warning")
            elif haz not in context["hazards"]:
                add("L002", r["id"], f"unknown hazard {haz}")
        if r["safety"] and not r["components"]:
            add("L002", r["id"], "safety requirement names no component")
        if r["safety"] and not r["hazards"]:
            add("L022", r["id"], "safety requirement names no hazard yet (#5)",
                "error" if r["status"] in DONE else "warning")
        if r["status"] == "held" and not r.get("hold_reason"):
            add("L020", r["id"], "held requirement needs hold_reason")
        if r["status"] == "superseded" and r.get("superseded_by") not in reqs:
            add("L026", r["id"], "superseded_by must name a requirement in the ledger")
        if r["id"] in impact(records, r["id"]):
            add("L023", r["id"], "depends on itself")
        if r["status"] in DONE:
            counted = check_counted(r)
            if not any(v["disposition"] == "accept" for v in counted):
                add("L013", r["id"], f"no independent human acceptance of revision {r['rev']}")
            if any(v["disposition"] == "reject" for v in counted):
                add("L021", r["id"], f"revision {r['rev']} has an unresolved rejection")
            if r["safety"] and not any(v["disposition"] == "accept" and norm(v["reviewer_role"]) in SAFETY_ROLES
                                       for v in counted):
                add("L018", r["id"], "needs acceptance by one of: " + ", ".join(sorted(SAFETY_ROLES)))
            for role in r.get("specialist_reviews", []):
                if not any(v["disposition"] == "accept" and norm(v["reviewer_role"]) == norm(role) for v in counted):
                    add("L028", r["id"], f"needs acceptance by {role}")
            for ref in r["depends_on"]:
                base = reqs.get(split_ref(ref)[0])
                if base and base["status"] not in DONE:
                    add("L023", r["id"], f"rests on {ref}, which is {base['status']}")
            for src in r["sources"]:
                if src in context["unopened"]:
                    add("L025", r["id"], f"{src} has not been opened")
            if norm(r["acceptance"]["threshold"]) in {"none", "", "tbd", "tbc", "nan"}:
                add("L015", r["id"], "threshold is still open")
        if r["status"] == "verified":
            ref = f"{r['id']}@{r['rev']}"
            linked = [v for v in vers.values() if ref in v["verifies"]]
            passing = [v for v in linked if v["result"] == "pass" and v["method"] == r["method"]
                       and any(x["disposition"] == "accept" for x in check_counted(v))
                       and not any(x["disposition"] == "reject" for x in check_counted(v))]
            if not passing:
                add("L014", r["id"], f"no reviewed passing {r['method']} of revision {r['rev']}")
            for v in linked:
                if v["result"] in {"fail", "inconclusive"}:
                    add("L014", r["id"], f"{v['id']} is {v['result']}")

    for r in revisioned.values():
        steps = {(c["from_rev"], c["to_rev"]) for c in changes if c["subject"] == r["id"]}
        missing = [n for n in range(1, r["rev"]) if (n, n + 1) not in steps]
        if missing:
            add("L016", r["id"], f"no change record for revision step(s) from {missing}")

    for v in vers.values():
        if not v["verifies"]:
            add("L010", v["id"], "links to no requirement")
        for ref in v["verifies"]:
            check_ref(v["id"], ref)
            if split_ref(ref)[0] not in reqs:
                add("L010", v["id"], f"{ref} is not a requirement in the ledger")
        if v["result"] == "pass":
            weak = v["evidence_kind"] in {"none", "estimate"}
            unphysical = v["method"] in {"test", "demonstration"} and v["evidence_kind"] != "physical"
            if weak or unphysical or not v["artifact"]:
                add("L019", v["id"], f"{v['method']} cannot pass on {v['evidence_kind']} evidence"
                    if v["artifact"] else "a pass needs an artifact")

    for c in changes:
        if c["subject"] not in revisioned:
            add("L002", c["id"], f"{c['subject']} does not exist")
            continue
        if c["to_rev"] == revisioned[c["subject"]]["rev"]:
            missing = sorted(set(impact(records, c["subject"])) - set(c["impacted"]))
            if missing:
                add("L017", c["id"], f"impact list omits {', '.join(missing)}")
    return findings


def impact(records, ident):
    """Everything that depends on a requirement, directly or transitively."""
    links = {}
    for r in records:
        for ref in r.get("depends_on", []) + r.get("verifies", []):
            links.setdefault(split_ref(ref)[0], set()).add(r["id"])
    found, queue = set(), [ident]
    while queue:
        for nxt in links.get(queue.pop(), ()):
            if nxt not in found:
                found.add(nxt)
                queue.append(nxt)
    return sorted(found)


def check_architecture(components, interfaces):
    """Port completeness, independent local safety ownership and substitution rules."""
    out = []
    known = {c["id"]: c for c in components["components"]}
    envs = {e["id"] for e in components["environments"]}
    seen = set()
    for port in interfaces["interfaces"]:
        if port["id"] in seen:
            out.append(("error", "I001", port["id"], "duplicate interface"))
        seen.add(port["id"])
        for side in ("provider", "consumer"):
            if port[side] not in known:
                out.append(("error", "I002", port["id"], f"unknown {side} {port[side]}"))
        for field in ("rev", "medium", "states", "owner_role", "issue", "failure_response", "compatibility"):
            if not port.get(field):
                out.append(("error", "I003", port["id"], f"missing {field}"))
        for env in port["environments"]:
            if env not in envs:
                out.append(("error", "I002", port["id"], f"unknown environment {env}"))
    owners = {}
    for act in interfaces["safety_actions"]:
        first = owners.setdefault(act["local_owner"], act["id"])
        if first != act["id"] and not act.get("shares_owner_because"):
            out.append(("error", "I013", act["id"], f"shares {act['local_owner']} with {first} without a stated reason"))
        owner = known.get(act["local_owner"])
        if owner is None:
            out.append(("error", "I002", act["id"], f"unknown owner {act['local_owner']}"))
        elif owner["location"] != "site" or not owner.get("safety_independent"):
            out.append(("error", "I010", act["id"], f"{act['local_owner']} is not an independent local owner"))
        if act["needs_network"] or act["needs_software_controller"]:
            out.append(("error", "I011", act["id"], "safety action depends on network or general software"))
        if not act.get("manual_means"):
            out.append(("error", "I012", act["id"], "no manual means recorded"))
    return out


def substitution(candidate, target_env, interface):
    """May a part qualified elsewhere be fitted here? Returns (allowed, reasons)."""
    reasons = []
    qualified = candidate.get("qualified_environments", [])
    if target_env not in qualified:
        reasons.append(f"not qualified for {target_env} (qualified: {', '.join(qualified) or 'none'})")
    if candidate.get("interface") != interface["id"]:
        reasons.append(f"built to {candidate.get('interface')}, port is {interface['id']}")
    elif candidate.get("interface_rev") != interface["rev"]:
        reasons.append(f"interface revision {candidate.get('interface_rev')}, port is {interface['rev']}")
    for key, value in interface.get("must_match", {}).items():
        if value is None:
            reasons.append(f"{key} is not yet specified for this port")
        elif candidate.get("properties", {}).get(key) != value:
            reasons.append(f"{key} is {candidate.get('properties', {}).get(key)}, port needs {value}")
    return not reasons, reasons


PRIVATE = re.compile(r"(?:drive|docs)\.google\.com/\S+|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY")


def private_findings(paths):
    out = []
    for path in paths:
        try:
            text = Path(path).read_text(encoding="utf-8")
        except (UnicodeDecodeError, FileNotFoundError):
            continue
        for n, line in enumerate(text.splitlines(), 1):
            if PRIVATE.search(line):
                out.append(("error", "P001", f"{path}:{n}", "private link or credential pattern"))
    return out
