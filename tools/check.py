"""Run every repository check. Exit status 1 on any error. Usage: python tools/check.py"""
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from earth import variants  # noqa: E402
from economics import expansion, model  # noqa: E402
from research import capacity  # noqa: E402
from tools import ledger, roadmap  # noqa: E402

LINK = re.compile(r"\]\((?!https?://|#|mailto:)([^)#\s]+)")


def tracked():
    out = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=ROOT, capture_output=True, text=True, check=True)
    return [ROOT / p for p in out.stdout.splitlines() if (ROOT / p).is_file()]


def findings():
    out, files = [], tracked()
    context = ledger.load_context(ROOT)
    records, malformed = [], False
    for path in sorted((ROOT / "requirements/ledger").glob("*.json")):
        doc = ledger.load_json(path)
        found = ledger.schema_findings(doc, ROOT)
        out += [(sev, code, f"{path.name} {subject}", message) for sev, code, subject, message in found]
        if any(f[0] == "error" for f in found):
            malformed = True
        else:
            records += doc["records"]
    if malformed:
        out.append(("warning", "L000", "-", "links to records in malformed ledgers will also be reported as missing"))
    out += ledger.check_records(records, context)
    out += ledger.check_architecture(ledger.load_json(ROOT / "architecture/components.json"),
                                     ledger.load_json(ROOT / "architecture/interfaces.json"))
    for path in files:
        if path.suffix == ".json":
            try:
                json.loads(path.read_text(encoding="utf-8"))
            except ValueError as err:
                out.append(("error", "F001", str(path.relative_to(ROOT)), f"invalid JSON: {err}"))
        if path.suffix == ".md":
            for target in LINK.findall(path.read_text(encoding="utf-8")):
                if not (path.parent / target).exists():
                    out.append(("error", "F002", str(path.relative_to(ROOT)), f"broken link {target}"))
    out += ledger.private_findings(files)
    economics = model.results()
    generated = {
        "research/capacity-results.json": json.dumps(capacity.results(), indent=1) + "\n",
        "economics/results.json": json.dumps(economics, indent=1) + "\n",
        "economics/results.md": model.markdown(economics),
        "economics/expansion-results.json": json.dumps(expansion.results(), indent=1) + "\n",
        "earth/variants-results.json": json.dumps(variants.results(), indent=1) + "\n",
        "roadmap/dependencies.md": roadmap.markdown(roadmap.load()),
    }
    for name, text in generated.items():
        path = ROOT / name
        if not path.exists() or path.read_text(encoding="utf-8") != text:
            out.append(("error", "F003", name, "generated file is out of date; rerun its script"))
    return out


def main():
    found = findings()
    for severity, code, subject, message in found:
        print(f"{severity}: {code} {subject}: {message}")
    suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"), top_level_dir=str(ROOT))
    ok = unittest.TextTestRunner(verbosity=1).run(suite).wasSuccessful()
    errors = sum(f[0] == "error" for f in found)
    print(f"{errors} error(s), {len(found) - errors} warning(s), tests {'passed' if ok else 'FAILED'}")
    return 1 if errors or not ok else 0


if __name__ == "__main__":
    sys.exit(main())
