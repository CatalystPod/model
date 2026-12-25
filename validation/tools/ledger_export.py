#!/usr/bin/env python3
"""Mirror the CSV registers of epics M, I and N into the shared ledger format. Standard library only.

python3 validation/tools/ledger_export.py          write the files
python3 validation/tools/ledger_export.py --check  fail if a file differs from the registers

The CSV files are the source. A threshold is null where no limit has been approved.
"""
import csv, json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
load = lambda p: list(csv.DictReader(open(ROOT / p, newline="", encoding="utf-8")))
# requirement: title | owner role | components | metric | operator | threshold | unit
META = """
SR-01|Trip works alone|functional safety|THERMAL-LIMITER EMERGENCY-SWITCH|demands without a trip, all links removed|==|0|count
SR-02|Trip shares nothing unreviewed|functional safety|THERMAL-LIMITER FACILITY-CTRL|shared parts without a signed exception|==|0|count
SR-03|Reset only at the equipment|functional safety|THERMAL-LIMITER EMERGENCY-SWITCH|resets accepted from a remote interface|==|0|count
SR-04|No remote close, reset or inhibit|OT security|SITE-PLATFORM FLEET ADVISOR|forbidden remote commands that act|==|0|count
SR-05|Command checks|OT security|SITE-PLATFORM FACILITY-CTRL|invalid commands accepted|==|0|count
SR-06|Isolation of every source|electrical protection|POWER-ENTRY UPS STANDBY|sources without a lockable isolation point|==|0|count
SR-07|Emergency switching by consequence|functional safety|EMERGENCY-SWITCH|loads that differ from the approved matrix|==|0|count
SR-08|Live battery parts identified|battery|UPS|live parts not named|==|0|count
SR-09|Battery arrangement tested|fire protection|UPS|differences from the tested arrangement|==|0|count
SR-10|One gas and agent strategy|fire protection|GAS-DETECT FIRE-PANEL|open conflicts in the strategy|==|0|count
SR-11|Exit without power|fire protection|EGRESS|failed exits with all power removed|==|0|count
SR-12|Relief on every section|pressure equipment|RELIEF-DEVICE CDU|isolable sections without relief|==|0|count
SR-13|Liquid away from live parts|mechanical|CDU RACK|joints above live parts without a barrier|==|0|count
SR-14|Limiter acts in time|thermal|THERMAL-LIMITER|time from cooling loss to load removal|<=|null|s
SR-15|Local alarm on lost readings|functional safety|LOCAL-ALARM|time from lost reading to local alarm|<=|null|s
SR-16|Mass measured before a lift|structural|ENCLOSURE|lifts without a weighing record|==|0|count
SR-17|Bypass record|site safety|THERMAL-LIMITER EMERGENCY-SWITCH|bypasses without owner, end time or measure|==|0|count
SR-18|No powered robot in occupied space|machinery safety|ENCLOSURE|powered robots in occupied space|==|0|count
SR-19|Substitution voids approval|quality|THERMAL-LIMITER EMERGENCY-SWITCH|substituted safeguard parts not reviewed|==|0|count
SR-20|Witnessed test before energising|electrical protection|POWER-ENTRY POWER-DIST|tests open at each site hold point|==|0|count
SR-21|Alarm is never the only protection|functional safety|LOCAL-ALARM|class H hazards that rest on an alarm alone|==|0|count
SR-22|Fluid release assessed|occupational hygiene|CDU AIR-COOLING HEAT-REJECT|concentration in the smallest occupied volume|<=|null|fraction of exposure limit
SR-23|Stored charge|electrical protection|UPS RACK-PDU|time to a safe voltage|<=|null|s
SR-24|DC interruption rating|electrical protection|PROTECTIVE-DEVICE POWER-DIST|devices rated below the fault study|==|0|count
SR-25|Fire alarm without network|fire protection|FIRE-PANEL|failed alarm functions with the network off|==|0|count
SR-26|Hot surfaces and liquid joints|mechanical|CDU HEAT-REJECT|surface temperature within reach|<=|null|degC
SR-27|Rack stability|structural|RACK|racks that tip or move in the approved test|==|0|count
SR-28|Intrusion alarm without network|physical security|ENCLOSURE LOCAL-ALARM|forced entries without a local alarm|==|0|count
SR-29|Exhaust and fuel|occupational hygiene|STANDBY GAS-DETECT|carbon monoxide at intakes and in occupied space|<=|null|ppm
SR-30|No unprotected work at height|site safety|ENCLOSURE HEAT-REJECT|routine tasks that need it|==|0|count
SR-31|Site structure and anchorage|structural|SITE-WORKS ENCLOSURE|site load cases above capacity|==|0|count
SR-32|Agent lock-off and warning|fire protection|FIRE-PANEL|releases signalled while occupied|==|0|count
SR-33|Guards on moving parts|machinery safety|AIR-COOLING CDU|starts with an open guard|==|0|count
SR-34|DC insulation and isolation|electrical protection|UPS BATTERY-TRIP|live DC parts within reach|==|0|count
SR-35|Water exclusion|mechanical|ENCLOSURE SITE-WORKS|water found at live equipment|==|0|count
SR-37|Cooling rides through a transfer|thermal|UPS CDU AIR-COOLING THERMAL-LIMITER|transfers where cooling stops while IT load stays on|==|0|count
SR-36|Fault protection in every mode|electrical protection|PROTECTIVE-DEVICE UPS STANDBY|supply modes that miss the study's trip time|==|0|count
"""
# Specialists who must accept in addition to an independent safety role (Session 1 rule L028).
E, P, S, M, B, O = ("electrical protection engineering", "pressure equipment engineering", "structural engineering",
                    "machinery safety", "battery specialist", "ot security")
SPECIALIST = {"SR-03": [O], "SR-04": [O], "SR-05": [O], "SR-06": [E], "SR-07": [E], "SR-08": [B], "SR-09": [B], "SR-10": [B],
              "SR-12": [P], "SR-13": [E], "SR-16": [S], "SR-18": [M], "SR-20": [E], "SR-23": [E], "SR-24": [E], "SR-26": [P],
              "SR-27": [S], "SR-31": [S], "SR-33": [M], "SR-34": [E, B], "SR-36": [E], "SR-37": [E]}
# The owner designs or runs the item, so the owner is never one of its reviewers.
OWNER = {"functional safety": "trip system design", "OT security": "control network design", "electrical protection": "electrical design",
         "battery": "power design", "fire protection": "fire system design", "pressure equipment": "cooling design",
         "mechanical": "mechanical design", "thermal": "thermal design", "structural": "enclosure design",
         "machinery safety": "mechanical design", "site safety": "site operations", "quality": "manufacturing",
         "occupational hygiene": "cooling design", "physical security": "site operations"}
meta = {m.split("|")[0]: m.split("|")[1:] for m in META.strip().splitlines()}
req, checks = load("safety/requirements.csv"), load("manufacturing/acceptance_matrix.csv")
name = lambda s: "REQ-M1-" + s[3:].zfill(3)
AUTHOR = "Session 5 (AI agent)"
KIND = {"review": "inspection", "FAT": "test", "SAT": "test"}


def requirement(r):
    title, owner, comps, metric, op, thr, unit = meta[r["id"]]
    how = {KIND[c["stage"]] for c in checks if r["id"] in c["requirement"].split(";")}
    return {"type": "requirement", "id": name(r["id"]), "rev": 1, "title": title, "statement": r["requirement"],
            "rationale": f"{r['id']} in safety/requirements.csv. Needed for {r['hazards'].replace(';', ', ')}.",
            "sources": ["ISSUE-5"], "source_class": "derived", "author": AUTHOR, "owner_role": OWNER[owner], "issue": 5,
            "status": "draft", "safety": True, "depends_on": [], "hazards": r["hazards"].split(";"),
            "components": ["CMP-" + c for c in comps.split()], "environments": ["ENV-EARTH-EDGE"],
            "acceptance": {"metric": metric, "operator": op, "threshold": None if thr == "null" else int(thr), "unit": unit,
                           "conditions": r["verification"]},
            "method": "test" if "test" in how else "inspection",
            **({"specialist_reviews": SPECIALIST[r["id"]]} if r["id"] in SPECIALIST else {})}


def verification(c):
    return {"type": "verification", "id": "VER-I4-" + c["id"][3:].zfill(3), "rev": 1, "title": c["characteristic"],
            "verifies": [name(s) + "@1" for s in c["requirement"].split(";")], "method": KIND[c["stage"]],
            "evidence_kind": "none", "configuration": "No unit exists", "artifact": None, "result": "planned", "author": AUTHOR}


def risk(epic, n, row):
    title, effect, cons, treat, owner, issue, reentry = row.split("|")
    return {"id": f"RSK-{epic}-{n:03}", "title": title, "cause_and_effect": effect, "likelihood": "unknown", "consequence": cons,
            "treatment": treat, "owner_role": owner, "issue": int(issue), "status": "open", "reentry_or_close": reentry}


RISKS = {"M": """
Heat outruns people|Draft figures show the limit about 6 s after total cooling loss, so a missing or shared limiter means harm or fire|S4|Independent automatic limiter; no credit for alarms|functional safety|5|Trip point and separation reviewed and tested
Agent retention against gas venting|One enclosed volume cannot hold agent and vent battery gas|S4|No lithium-ion battery in the IT volume|fire protection|5|Signed strategy for the exact arrangement
Fault not cleared on battery supply|An inverter may feed too little current to trip protection|S4|Study of every supply mode|electrical protection|5|Approved study and site test
No site, seller or signatory|Obligations cannot be confirmed|legal|Release hold on RQ-1 to RQ-7|project owner|7|Site and company named; counsel review
Security policy untested|Real devices may not follow the written zones|S4|Bench test before any fleet link|OT security|8|Authorised bench test passes
Signed but flawed fallback|A rollback can restore a known weakness|S3|Fallback must be trusted today|product security|23|Tabletop held with real people
""", "I": """
Hidden dependency|A substitution affects a part that nobody recorded as dependent|S4|Reviewer asks for missing links; depends_on records|configuration management|21|First real design reconciled
No confirmed enclosure|No supplier evidence for high-density liquid cooling|cost and schedule|Broaden the search; compare own design|procurement|38|Source opened and quote held
Assumed station hours|Real build time may break the line balance|cost and schedule|Measure on a mock-up|industrial engineering|39|Timed pilot build
Tests without limits|28 of 38 factory checks have no approved limit or input|S4|Release rule blocks shipping|quality|49|Limits approved by discipline
Two configurations in use|Draft inputs describe a 32.4 kW first module and 105 to 152 kW reference cases|S4|Do not mix them; no design basis until one is released|systems engineering|49|One released configuration
""", "N": """
Slow recovery|Six of eleven draft targets are missed on assumed times|service|Do not promise recovery time|site operations|43|Timed restore on a bench
Staffing out of proportion|Two seats need 10 to 13 people, plus eight trained local leads per site group|cost|Host at a staffed site or contract the desk|project owner|41|Funded staffing plan
Plant command epochs unproven|Old commands could act after a restore|S4|Refuse remote commands until tested; #47 owns the epoch|functional safety|43|Reviewed #47 design and a test on real hardware pass
No field reliability data|Availability would be a guess|service|Publish no availability figure|reliability|42|Data from the pilot
Open end-of-life duties|Waste and transport rules depend on the site|legal and environmental|Keep records open without receipts|environmental|44|Specialist confirms the route
"""}
out = {"requirements/ledger/M.json": {"schema_version": "1.0", "records": [requirement(r) for r in req]},
       "requirements/ledger/I.json": {"schema_version": "1.0", "records": [verification(c) for c in checks]}}
for e, text in RISKS.items():
    out[f"risk-register/{e}.json"] = {"schema_version": "1.0", "rev": 1,
        "scale": "Consequence S1 to S4 as in safety/M1.md, or the kind of loss. Likelihood is unknown: no data exists.",
        "risks": [risk(e, n, row) for n, row in enumerate(text.strip().splitlines(), 1)]}

bad = [] if set(meta) == {r["id"] for r in req} else ["META does not match requirements.csv"]
REVIEWERS = {E, P, S, M, B, O, "independent safety engineering", "functional safety", "fire protection engineering"}
if set(OWNER.values()) & REVIEWERS:
    bad.append("an owner role is also a reviewer role")
for r in req:
    if "shall" not in r["requirement"]:
        bad.append(f"{r['id']} has no 'shall'")
for p, data in out.items():
    text = json.dumps(data, indent=1, ensure_ascii=False) + "\n"
    f = ROOT / p
    if "--check" in sys.argv:
        if not f.exists() or f.read_text(encoding="utf-8") != text:
            bad.append(f"{p} differs from the registers")
    else:
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding="utf-8")
open_limits = sum(r["acceptance"]["threshold"] is None for r in out["requirements/ledger/M.json"]["records"])
print(f"{len(req)} requirements ({open_limits} with an open threshold), {len(checks)} planned verifications, "
      f"{sum(len(v['risks']) for k, v in out.items() if 'risk' in k)} risks")
for b in bad:
    print("FAIL", b)
print("RESULT:", "FAIL" if bad else "PASS (mirror only, all records draft or planned)")
sys.exit(bool(bad))
