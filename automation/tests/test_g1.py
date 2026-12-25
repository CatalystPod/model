import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "reference"))
import cpauto  # noqa: F401,E402  (adds cpref to the path)
from cpauto.proposals import Gate, tool_manifest_violations  # noqa: E402
from cpref.common import digest, load, merge  # noqa: E402

FX = load(Path(__file__).resolve().parents[1] / "fixtures" / "g1-cases.json")


def build(case, n=1):
    p = merge(FX["base_proposal"], case.get("patch", {}))
    if n > 1:
        p["proposal_id"], p["nonce"] = f"prop-{n:04d}", f"nonce-{n:08d}"
    p["digest"] = digest(p)
    return merge(p, case.get("tamper", {}))


def run_case(case):
    gate, out = Gate(FX["policy"], "site-a"), []
    p = build(case)
    base_local = merge(FX["base_local"], case.get("local", {}))
    for n in range(2, case.get("repeat_submit", 1) + 1):
        gate.submit(FX["callers"]["agent"], build(case, n), base_local, FX["now"])
    for step in case["steps"]:
        now = step.get("at", FX["now"])
        local = merge(base_local, step.get("local", {}))
        if step["do"] == "submit":
            got = gate.submit(FX["callers"][step["as"]], copy.deepcopy(p), local, now)
        elif step["do"] == "handoff":
            got = gate.handoff(p["proposal_id"], now)
        else:
            got = gate.decide(FX["callers"][step["as"]], {
                "schema": "cp.approval/1.0", "proposal_id": p["proposal_id"], "proposal_digest": p["digest"],
                "decision": step["do"].upper(), "reason": "synthetic decision", "decided_at": now}, local, now)
        out.append((step, got))
    return gate, out


class G1(unittest.TestCase):
    def test_cases(self):
        for case in FX["cases"]:
            gate, results = run_case(case)
            for step, got in results:
                with self.subTest(case=case["id"], step=step):
                    if step["do"] == "handoff":
                        self.assertEqual(got["valid"], step["valid"])
                        self.assertIsNone(got["command"])
                    else:
                        self.assertEqual((got["state"], got["codes"]), (step["state"], step["codes"]))
            self.assertTrue(gate.audit_intact())

    def test_missing_local_state_refuses(self):
        gate = Gate(FX["policy"], "site-a")
        got = gate.submit(FX["callers"]["agent"], build({}), None, FX["now"])
        self.assertEqual(got["codes"], ["LOCAL_STATE_UNAVAILABLE"])

    def test_malformed_payloads_are_refused_not_raised(self):
        for patch in ({"target": "plant"}, {"created_at": "yesterday"}, {"not_after": "2027-01-15T10:20:00"}):
            gate = Gate(FX["policy"], "site-a")
            got = gate.submit(FX["callers"]["agent"], build({"patch": patch}), FX["base_local"], FX["now"])
            self.assertEqual(got["codes"], ["SCHEMA_INVALID"])

    def test_approval_is_bound_to_digest(self):
        gate = Gate(FX["policy"], "site-a")
        gate.submit(FX["callers"]["agent"], build({}), FX["base_local"], FX["now"])
        got = gate.decide(FX["callers"]["lead"], {
            "schema": "cp.approval/1.0", "proposal_id": "prop-0001", "proposal_digest": "sha256:" + "0" * 64,
            "decision": "APPROVE", "reason": "synthetic", "decided_at": FX["now"]}, FX["base_local"], FX["now"])
        self.assertEqual(got["codes"], ["APPROVAL_NOT_BOUND"])

    def test_audit_tamper_is_detected(self):
        gate, _ = run_case(FX["cases"][0])
        gate.audit[0]["actor"] = "someone-else"
        self.assertFalse(gate.audit_intact())

    def test_tool_manifest(self):
        self.assertEqual(tool_manifest_violations(FX["tool_manifests"]["allowed"]), [])
        self.assertGreaterEqual(len(tool_manifest_violations(FX["tool_manifests"]["refused"])), 4)

    def test_model_exposes_no_actuation(self):
        import cpauto.proposals as m
        names = [n.lower() for n in dir(Gate) + dir(m)]
        self.assertFalse([n for n in names if any(w in n for w in ("execute", "write", "send", "command"))])


if __name__ == "__main__":
    unittest.main()
