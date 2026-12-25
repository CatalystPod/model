"""Epics F and H: ledger, validation tables and risk tables must agree."""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = {"F": "electronics/index.md", "H": "digital-twin/index.md"}


class Ledger(unittest.TestCase):
    def test_records(self):
        every = {e: json.loads((ROOT / f"requirements/ledger/{e}.json").read_text())["records"] for e in DOC}
        refs = {f"{r['id']}@{r['rev']}" for rs in every.values() for r in rs}
        for e, rs in every.items():
            req = {r["id"]: r for r in rs if r["type"] == "requirement"}
            ver = {v: r for r in rs if r["type"] == "verification" for v in r["verifies"]}
            text = "".join(p.read_text() for p in (ROOT / "validation").glob(f"{e}[0-9].md"))
            self.assertEqual(set(req), set(re.findall(r"^\| (REQ-\w+-\d{3})@1 ", text, re.M)))
            for i, r in req.items():
                with self.subTest(i):
                    self.assertIn(" shall ", r["statement"])
                    self.assertLessEqual(set(r["depends_on"]), refs)
                    self.assertIn(r["status"], ("draft", "held"))  # only people move these on
                    self.assertEqual(r["status"] == "held", r["acceptance"]["threshold"] is None)
                    v = ver[i + "@1"]
                    self.assertEqual(v["method"], r["method"])
                    self.assertNotEqual(v["evidence_kind"], "physical")  # none exists yet
                    if i.startswith("REQ-H3-") or i == "REQ-F2-001":  # modelled on one module only
                        self.assertEqual(r["environments"], ["ENV-EARTH-EDGE"])
                    if v["method"] in ("test", "demonstration"):
                        self.assertEqual((v["result"], v["evidence_kind"]), ("planned", "none"))

    def test_risks(self):
        for e, doc in DOC.items():
            ids = [r["id"] for r in json.loads((ROOT / f"risk-register/{e}.json").read_text())["risks"]]
            self.assertEqual(ids, re.findall(r"^\| (RSK-\w-\d{3}) ", (ROOT / doc).read_text(), re.M))


if __name__ == "__main__":
    unittest.main()
