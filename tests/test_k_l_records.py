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
            self.assertEqual([[r["cause_and_effect"].split()[0], r["title"], r["likelihood"], r["consequence"],
                               r["treatment"], r["owner_role"]] for r in data],
                             [[r[0], r[1], r[2].lower(), r[3].lower(), r[4], r[5]] for r in rows])

    def test_requirements(self):
        for e in AREAS:
            reqs = json.loads((ROOT/"requirements/ledger"/(e + ".json")).read_text())["records"]
            reqs = [r for r in reqs if r["type"] == "requirement"]
            self.assertEqual(len({r["id"] for r in reqs}), len(reqs))
            for r in reqs:
                self.assertRegex(r["id"], r"^REQ-%s\d-\d{3}$" % e)
                self.assertIn(" shall ", r["statement"])
                self.assertEqual(r["status"], "held" if r["acceptance"]["threshold"] is None else "draft")

    def test_hazards_stay_unassessed(self):
        for area, prefix in (("subsea", "HZS"), ("space", "HZO")):
            rows = list(csv.DictReader((ROOT/area/"hazards.csv").read_text().splitlines()))
            self.assertEqual([r["id"] for r in rows], ["%s-%02d" % (prefix, i + 1) for i in range(len(rows))])
            for r in rows:
                self.assertNotIn(None, r)
                self.assertTrue(all(r.values()), r["id"])
                self.assertEqual((r["severity"], r["status"]), ("not assessed", "draft, not reviewed"))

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
