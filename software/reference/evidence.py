#!/usr/bin/env python3
"""Write or check the generated trace evidence in validation/evidence/.

  python3 software/reference/evidence.py          rewrite the files
  python3 software/reference/evidence.py --check  fail if a file is out of date
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "software" / "reference"), str(ROOT / "automation" / "reference"), str(ROOT / "automation" / "tests")]

from cpauto import diagnosis, scheduling, study  # noqa: E402
from cpref import trace_b1, trace_b3, trace_b5, trace_b6, trace_b7  # noqa: E402
from cpref.common import load  # noqa: E402
from cpref.placement import decide  # noqa: E402


def b2():
    from cpref.assets import Registry
    from cpref.common import merge
    fx, rows = load(ROOT / "software/fixtures/b2-cases.json"), []
    for case in fx["cases"]:
        r = Registry("site-a")
        for row in fx["expected"]:
            r.expect(*row)
        first = r.assets[r.enroll(fx["base"])["asset_id"]]
        r.pass_test(first["asset_id"], 1, first["installations"][-1]["installation_id"], "ev-1")
        at = "2027-02-01T08:00:00Z"
        if case.get("retire_first"):
            r.retire(first["asset_id"], at, "wo-1")
        ids = {} if case.get("same_request") else {"request_id": "req-2", "observed_at": at}
        got = r.enroll(merge(fx["base"], {**ids, **case["patch"]}))
        rows.append({"id": case["id"], "title": case["title"], "status": got["status"], "accepted": got["accepted"],
                     "first_unit_state": first["state"], "first_unit_epoch": first["identity_epoch"]})
    return {"cases": rows}


def b4():
    from cpref.common import merge
    fx, rows = load(ROOT / "software/fixtures/b4-cases.json"), []
    for case in fx["cases"]:
        snap = merge(fx["snapshot"], case.get("snapshot_patch", {}))
        snap["nodes"] = [merge(n, case.get("node_patch", {}).get(n["node"], {})) for n in snap["nodes"]]
        got = decide(merge(fx["requests"][case["request"]], case.get("patch", {})), snap, fx["now"])
        rows.append({"id": case["id"], "title": case["title"], "decision": got["decision"], "reasons": got["reasons"],
                     "nodes": [a["node"] for a in got["assignments"]]})
    return {"cases": rows}


def b5():
    out = trace_b5.run()
    out.pop("_desk")
    return out


def g1():
    from test_g1 import FX, run_case
    return {"cases": [{"id": c["id"], "title": c["title"],
                       "steps": [{"do": step["do"], "as": step.get("as"), **got} for step, got in run_case(c)[1]]} for c in FX["cases"]]}


BUILDERS = {"B1": trace_b1.run, "B2": b2, "B3": trace_b3.run, "B4": b4, "B5": b5, "B6": trace_b6.run, "B7": trace_b7.run,
            "G1": g1, "G2": diagnosis.run, "G3": scheduling.run, "STUDY": study.run}


def main(argv):
    folder, stale = ROOT / "validation" / "evidence", []
    for name, build in BUILDERS.items():
        text = json.dumps(build(), indent=1, sort_keys=True) + "\n"
        path = folder / f"{name}.json"
        if "--check" in argv:
            if not path.exists() or path.read_text(encoding="utf-8") != text:
                stale.append(name)
        else:
            path.write_text(text, encoding="utf-8")
    if stale:
        print("out of date:", ", ".join(stale))
        return 1
    print("evidence", "current" if "--check" in argv else "written", "for", ", ".join(BUILDERS))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
