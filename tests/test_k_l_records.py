"""Record checks for epics K and L: links, evidence IDs, ledgers, obligations. Run from any folder."""
import csv
import json
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
AREAS = {"K": "subsea", "L": "space"}


def docs():
    for d in ("subsea", "space", "shared"):
        yield from (ROOT/d).glob("*.md")
    for d in ("validation", "decisions"):
        yield from (ROOT/d).glob("[KL]*.md")


class Records(unittest.TestCase):
    def test_relative_links(self):
        for f in docs():
            for link in re.findall(r"\]\((?!https?:|#)([^)#]+)", f.read_text()):
                self.assertTrue((f.parent/link).exists(), (f.name, link))

    def test_evidence_ids(self):
        text = "\n".join(f.read_text() for f in docs() if f.name != "evidence.md")
        for e, area in AREAS.items():
            defined = set(re.findall(r"^\| (%s-E\d\d) " % e, (ROOT/area/"evidence.md").read_text(), re.M))
            used = set(re.findall(r"\b%s-E\d\d\b" % e, text + (ROOT/area/"obligations.csv").read_text()))
            self.assertEqual(used - defined, set())

    def test_risk_json_matches_the_document(self):
        for e, area in AREAS.items():
            rows = [[c.strip() for c in l.strip().strip("|").split("|")]
                    for l in (ROOT/area/"risks.md").read_text().splitlines() if l.startswith("| %sR-" % e)]
            data = json.loads((ROOT/"risk-register"/(e + ".json")).read_text())["risks"]
            self.assertEqual([[r["local_id"], r["risk"], r["likelihood"], r["severity"], r["control"], r["owner_role"]]
                              for r in data], [r[:6] for r in rows])
            self.assertTrue(all(r["accepted_by"] is None for r in data))

    def test_requirements(self):
        for e in AREAS:
            reqs = json.loads((ROOT/"requirements/ledger"/(e + ".json")).read_text())["requirements"]
            self.assertEqual(len({r["id"] for r in reqs}), len(reqs))
            for r in reqs:
                self.assertRegex(r["id"], r"^REQ-%s\d-\d{3}$" % e)
                self.assertIn(" shall ", r["statement"])
                self.assertTrue((ROOT/r["source"]).exists(), r["id"])
                self.assertEqual((r["status"], r["approver"], r["verification"]), ("draft", None, None))

    def test_obligations_claim_no_signature(self):
        for area in AREAS.values():
            rows = list(csv.DictReader((ROOT/area/"obligations.csv").read_text().splitlines()))
            self.assertTrue(rows)
            for r in rows:
                self.assertNotIn(None, r)
                self.assertEqual((r["domain"], r["signatory"], r["blocks_release"]),
                                 ("subsea" if area == "subsea" else "orbital", "UNASSIGNED", "yes"))


if __name__ == "__main__":
    unittest.main()
