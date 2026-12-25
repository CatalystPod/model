"""Checks the written contracts: schemas, JSON examples, links and evidence freshness."""
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "software" / "reference"))
from cpref.common import CONTRACT_DIRS, load  # noqa: E402

OWNED = [p for pattern in ("software/*.md", "automation/*.md", "validation/B*.md", "validation/G*.md", "decisions/B*.md", "decisions/G*.md")
         for p in ROOT.glob(pattern)]
SCHEMAS = {load(p)["$id"]: load(p) for d in CONTRACT_DIRS for p in d.glob("*.schema.json")}


class Docs(unittest.TestCase):
    def test_schemas_are_valid(self):
        from jsonschema import Draft202012Validator
        self.assertGreaterEqual(len(SCHEMAS), 18)
        for s in SCHEMAS.values():
            Draft202012Validator.check_schema(s)

    def test_json_examples_validate(self):
        from jsonschema import Draft202012Validator
        checked = 0
        for path in OWNED:
            for block in re.findall(r"```json\n(.*?)```", path.read_text(encoding="utf-8"), re.S):
                with self.subTest(file=path.name, block=block[:60]):
                    data = json.loads(block)
                    self.assertIn(data["schema"], SCHEMAS)
                    errors = [e.message for e in Draft202012Validator(SCHEMAS[data["schema"]]).iter_errors(data)]
                    self.assertEqual(errors, [])
                    checked += 1
        self.assertGreaterEqual(checked, 15)

    def test_relative_links_resolve(self):
        for path in OWNED:
            for target in re.findall(r"\]\((?!https?://|#)([^)#]+)", path.read_text(encoding="utf-8")):
                with self.subTest(file=path.name, target=target):
                    self.assertTrue((path.parent / target).exists())

    def test_every_issue_has_its_three_files(self):
        for n in range(1, 8):
            for folder in ("software", "validation", "decisions"):
                self.assertTrue((ROOT / folder / f"B{n}.md").exists(), f"{folder}/B{n}.md")
        for n in range(1, 4):
            for folder in ("automation", "validation", "decisions"):
                self.assertTrue((ROOT / folder / f"G{n}.md").exists(), f"{folder}/G{n}.md")

    def test_evidence_is_current(self):
        got = subprocess.run([sys.executable, str(ROOT / "software/reference/evidence.py"), "--check"], capture_output=True, text=True)
        self.assertEqual(got.returncode, 0, got.stdout + got.stderr)

    def test_nothing_private_is_published(self):
        for path in [p for d in ("software", "automation", "validation", "decisions") for p in (ROOT / d).rglob("*") if p.is_file() and p.suffix in (".md", ".json", ".py")]:
            if path.name == "test_docs.py":
                continue
            text = path.read_text(encoding="utf-8")
            self.assertIsNone(re.search(r"(drive|docs)\.google\.com|BEGIN [A-Z ]*PRIVATE KEY|AKIA[0-9A-Z]{16}|\b(?:10|192\.168|172\.(?:1[6-9]|2\d|3[01]))(?:\.\d{1,3}){2,3}\b", text), path)


if __name__ == "__main__":
    unittest.main()
