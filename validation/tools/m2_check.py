#!/usr/bin/env python3
"""CP-M2 obligation register checks. Standard library only."""
import collections, csv, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parents[2] / "regulatory"
KINDS = {"law": "legal", "statutory accident insurer rule": "legal", "law through adopted code and worker rules": "legal",
         "administrative rule": "legal", "recognised technical rule": "contract",
         "contractual": "contract", "contractual with regulated tariff": "contract",
         "contractual or recognised practice": "contract", "voluntary": "voluntary", "proposed": "not in force"}
DOMAINS = {"product placement", "building", "worker safety", "utility", "fire", "pressure", "refrigerant", "water",
           "emissions", "data", "export", "transport", "waste"}
errors = []


def need(ok, msg):
    if not ok:
        errors.append(msg)


rows = list(csv.DictReader(open(ROOT / "obligations.csv", newline="", encoding="utf-8")))
std = list(csv.DictReader(open(ROOT / "standards.csv", newline="", encoding="utf-8")))
need(len({r["id"] for r in rows}) == len(rows), "duplicate id")
table = collections.Counter()
for r in rows:
    i = r["id"]
    need(r["kind"] in KINDS, f"{i} unknown kind")
    need(r["access"] in ("index", "secondary", "memory"), f"{i} access claims more than was done")
    need(r["applicability"] in ("likely", "open", "unlikely"), f"{i} applicability is not the agent's to confirm")
    for k in ("authority_to_confirm", "edition_or_date", "trigger", "rationale", "evidence_owner", "signatory"):
        need(r[k], f"{i} empty {k}")
    if KINDS.get(r["kind"]) == "legal" and r["applicability"] != "unlikely" and i != "DE-16":
        need(r["blocks_release"] == "yes", f"{i} open legal duty does not block release")
    if KINDS.get(r["kind"]) == "voluntary":
        need(r["blocks_release"] == "no", f"{i} voluntary item shown as mandatory")
    if r["access"] != "memory":
        need(r["source"].startswith("https://"), f"{i} no source")
    table[r["case"], KINDS.get(r["kind"])] += 1
for case in ("DE", "US-VA"):
    have = {r["domain"] for r in rows if r["case"] == case}
    need(DOMAINS <= have, f"{case} lacks {DOMAINS - have}")
need(all(all(r.values()) for r in std), "standards register has an empty field")
for (case, kind), n in sorted(table.items()):
    print(f"{case:6} {kind:13} {n}")
print("block release:", sum(r["blocks_release"] == "yes" for r in rows), "of", len(rows),
      "| from memory only:", sum(r["access"] == "memory" for r in rows), "| standards:", len(std))
for e in errors:
    print("FAIL", e)
print("RESULT:", "FAIL" if errors else "PASS (register rules only, not legal advice)")
sys.exit(bool(errors))
