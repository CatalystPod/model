import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "reference"))
from cpref.common import load, merge, plus, schema_errors  # noqa: E402
from cpref.placement import Placer, accelerator_need_gb, decide, kv_cache_gb  # noqa: E402

FX = load(Path(__file__).resolve().parents[1] / "fixtures" / "b4-cases.json")


def inputs(case):
    snap = merge(FX["snapshot"], case.get("snapshot_patch", {}))
    snap["nodes"] = [merge(n, case.get("node_patch", {}).get(n["node"], {})) for n in snap["nodes"]]
    return merge(FX["requests"][case["request"]], case.get("patch", {})), snap


class B4(unittest.TestCase):
    def test_cases(self):
        for case in FX["cases"]:
            with self.subTest(case=case["id"]):
                req, snap = inputs(case)
                self.assertEqual(schema_errors("capacity-snapshot", snap), [])
                got = decide(req, snap, FX["now"])
                self.assertEqual(schema_errors("placement-decision", got), [])
                self.assertEqual((got["decision"], sorted(got["reasons"])), (case["decision"], sorted(case["reasons"])))
                self.assertEqual([a["node"] for a in got["assignments"]], case.get("nodes", []))
                self.assertEqual(got.get("degraded_policy"), case.get("degraded_policy"))

    def test_memory_arithmetic(self):
        self.assertAlmostEqual(kv_cache_gb(80, 8, 128, 2, 32 * 8192), 85.899, places=3)
        mem = FX["requests"]["inference"]["per_replica"]["accelerator_memory"]
        self.assertAlmostEqual(accelerator_need_gb(mem, 2), 124.8975, places=3)
        self.assertGreater(accelerator_need_gb(mem, 1), 141)

    def test_idempotent_and_no_double_commit(self):
        p = Placer()
        req, snap = inputs(FX["cases"][5])
        first = p.post(req, snap, FX["now"])
        self.assertEqual(p.post(req, snap, FX["now"]), first)
        rival = merge(req, {"request_id": "pl-rival"})
        self.assertEqual(p.post(rival, snap, FX["now"])["decision"], "DEFER")
        self.assertEqual(p.post(merge(req, {"replicas": 1}), snap, FX["now"])["code"], "REQUEST_ID_REUSED")
        # An unclaimed reservation lapses; the snapshot, still fresh, then shows free capacity.
        later = plus(FX["now"], 301)
        fresh = copy.deepcopy(snap)
        for kind in fresh["headroom"].values():
            for d in kind.values():
                d["observed_at"] = later
        self.assertEqual(p.post(merge(rival, {"request_id": "pl-3"}), fresh, later)["decision"], "ADMIT")

    def test_never_exceeds_any_domain(self):
        """Fill the site one replica at a time and recompute every domain total independently."""
        p, snap = Placer(), copy.deepcopy(FX["snapshot"])
        nodes = {n["node"]: n for n in snap["nodes"]}
        placed = []
        for i in range(60):
            r = merge(FX["requests"]["cpu"], {"request_id": f"r{i}", "replicas": 1, "spread": "none", "per_replica": {"cpu": 1, "memory_gb": 1, "power_w": 1900}})
            got = p.post(r, snap, FX["now"])
            placed += [a["node"] for a in got["assignments"]]
        for kind, field in (("electrical", "circuit"), ("thermal", "cooling")):
            for name, d in FX["snapshot"]["headroom"][kind].items():
                added = 1900 * sum(nodes[n][field] == name for n in placed)
                self.assertLessEqual(d["used_w"] + added, d["limit_w"] - d["reserve_w"])
        self.assertGreater(len(placed), 5)


if __name__ == "__main__":
    unittest.main()
