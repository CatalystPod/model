import json
import unittest

from earth import variants
from economics import expansion, model
from research import capacity
from tools import gates, ledger, roadmap

ROOT = ledger.ROOT


class Capacity(unittest.TestCase):
    def test_historical_arithmetic(self):
        self.assertAlmostEqual(6.3, capacity.it_load_kw(150, racks=1, containers=1))
        self.assertAlmostEqual(138.6, capacity.it_load_kw(150, containers=1))
        self.assertAlmostEqual(831.6, capacity.it_load_kw(150))

    def test_22_racks_do_not_fit(self):
        for depth in (1100, 1200):
            fit = capacity.rack_fit(22, 600, depth)
            self.assertFalse(fit["one_row"]["fits"] or fit["two_rows"]["fits"])


class Economics(unittest.TestCase):
    v = model.base_inputs()

    def test_annual_cash_flow_reconciles_to_unit_cost(self):
        for alt in model.ALTERNATIVES:
            rows = model.cash_flows(alt, "edge-3", 0.5, 0.1387, self.v)
            s = model.summarize(rows, 0.1)
            recovered = sum(r["accepted_jobs"] * s["usd_per_1000_jobs"] / 1000 / 1.1 ** r["year"] for r in rows)
            self.assertAlmostEqual(s["pv_cost"], recovered, places=4)
            for r in rows:
                self.assertAlmostEqual(r["total"], sum(r["costs"].values()))

    def test_managed_cost_by_hand(self):
        v = {**self.v, "ramp": [], "managed_fte": 0, "managed_extras_rate": 0, "managed_availability": 1,
             "accepted_fraction": 1, "discount_rate": 0}
        jobs_per_hour = 24525 * 0.35 / 500 * 3600
        by_hand = 8 * 3.92 / 0.7 / jobs_per_hour * 1000
        self.assertAlmostEqual(by_hand, model.unit_cost("managed", "edge-3", 0.4, 0.1, v)["usd_per_1000_jobs"])

    def test_zero_jobs_is_undefined_not_zero(self):
        for alt in model.ALTERNATIVES:
            s = model.unit_cost(alt, "edge-3", 0.0, 0.1, self.v)
            self.assertIsNone(s["usd_per_1000_jobs"])
            self.assertIn("undefined", s["status"])

    def test_break_even_is_a_crossing_or_none(self):
        u = model.break_even("owned", "managed", "20ft-6", 0.1387, self.v)
        gap = [model.unit_cost("owned", "20ft-6", x, 0.1387, self.v)["usd_per_1000_jobs"]
               - model.unit_cost("managed", "20ft-6", x, 0.1387, self.v)["usd_per_1000_jobs"] for x in (u - 0.01, u + 0.01)]
        self.assertGreater(gap[0], 0)
        self.assertLess(gap[1], 0)
        self.assertIsNone(model.break_even("owned", "colocation", "20ft-6", 0.1387, self.v))

    def test_parity_rate(self):
        rate = model.parity_colo_rate("edge-3", 0.5, 0.1387, self.v)
        a = model.unit_cost("owned", "edge-3", 0.5, 0.1387, self.v)["usd_per_1000_jobs"]
        b = model.unit_cost("colocation", "edge-3", 0.5, 0.1387, {**self.v, "colo_rate": rate})["usd_per_1000_jobs"]
        self.assertAlmostEqual(a, b)

    def test_expansion_probabilities_and_bound(self):
        self.assertAlmostEqual(1, sum(expansion.capacity_states(6, 0.005, 0.1)))
        self.assertAlmostEqual(2160 / 2.302585, expansion.mtbf_lower_bound(2160, 0), places=3)


class Gates(unittest.TestCase):
    def load(self, name):
        return json.loads((ROOT / name).read_text(encoding="utf-8"))

    def test_no_workload_qualifies_yet(self):
        for card in self.load("strategy/workloads.json")["cards"]:
            self.assertEqual("not eligible", gates.workload_gate(card)[0])

    def test_missing_quality_or_demand_blocks(self):
        card = self.load("strategy/workloads.json")["cards"][0]
        card.update(demand_evidence="trace", quality_evidence="test set")
        self.assertEqual("not eligible", gates.workload_gate(card)[0])
        proof = {"reference": "synthetic", "date": "2026-12-25", "reviewer": "reviewer-b"}
        card.update(demand_evidence=proof, quality_evidence=proof)
        self.assertEqual("eligible for pilot review", gates.workload_gate(card)[0])
        for field in ("quality_floor", "demand_threshold"):
            for empty in (None, {}, {"value": None}):
                broken = {**card, "envelope": {**card["envelope"], field: empty}}
                self.assertEqual("not eligible", gates.workload_gate(broken)[0])

    def test_site_blockers(self):
        ok = {"independent_reviewer": "x", "evidence": {k: "accepted" for k in gates.SITE_BLOCKERS}}
        self.assertEqual("ready for release review", gates.site_gate(ok)[0])
        for key in ("access_route", "fault_level_data", "fire_authority_review"):
            self.assertEqual("blocked", gates.site_gate({**ok, "evidence": {**ok["evidence"], key: "failed"}})[0])

    def test_prototype_is_held_and_each_cause_holds(self):
        self.assertEqual("hold", gates.prototype_gate(self.load("earth/prototype-package.json"))[0])
        self.assertEqual("hold", gates.prototype_gate({"interfaces": [], "budgets": [], "open_hazards": [], "authorities": {}})[0])
        ok = {"hazard_review": "synthetic", "interfaces": [{"id": "I", "owner_role": "o", "state": "agreed"}], "open_hazards": [], "authorities": {"a": "p"},
              "budgets": [{"name": "b", "unit": "kW", "margin": 0.1, "cases": {"n": [10, 12]}}]}
        self.assertEqual("ready for prototype review", gates.prototype_gate(ok)[0])
        for change in ({"open_hazards": ["h"]}, {"hazard_review": None}, {"authorities": {"a": None}},
                       {"budgets": [{"name": "b", "unit": "kW", "margin": 0.1, "cases": {"n": [10, 10.5]}}]}):
            self.assertEqual("hold", gates.prototype_gate({**ok, **change})[0])

    def test_pilot_outcomes(self):
        doc = self.load("earth/pilot-decisions.json")
        for case in doc["cases"]:
            self.assertEqual(case["expected"], gates.pilot_decision(case["data"], doc["limits"])[0], case["name"])
        base = doc["cases"][-1]["data"]
        for field in gates.PILOT_FIELDS:
            for bad in (None, float("nan"), "no"):
                self.assertEqual("hold", gates.pilot_decision({**base, field: bad}, doc["limits"])[0])

    def test_agent_access_traces(self):
        doc = self.load("architecture/agent-roles.json")
        self.assertEqual(list("ABCDEFGHIJKLMN"), [r["workstream"] for r in doc["roles"]])
        for t in doc["traces"]:
            role = next(r for r in doc["roles"] if r["workstream"] == t["role_workstream"])
            role = {**role, "projects": ["catalystpod"], "expires": "2027-01-24"}
            self.assertEqual(t["expected"], gates.access_request(role, t["request"])[0], t["name"])

    def test_variants_and_roadmap(self):
        r = variants.results()["rack 1200 mm deep"]
        self.assertTrue(r["20ft-6"]["longitudinal_vetoes"] and r["40ft-12"]["longitudinal_vetoes"])
        self.assertFalse(r["edge-3"]["longitudinal_vetoes"] or r["pb-12"]["longitudinal_vetoes"])
        self.assertIn("conditional", r["40ft-12"]["transverse_layout"])
        self.assertIn("rejected", r["20ft-6"]["transverse_layout"])
        issues = roadmap.load()
        self.assertEqual(63, sum(map(len, roadmap.waves(issues))))
