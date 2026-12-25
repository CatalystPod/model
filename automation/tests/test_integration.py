"""One normal case and one failure followed across package boundaries (epics B and G)."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "automation" / "reference"), str(ROOT / "software" / "reference")]
from cpauto.proposals import Gate  # noqa: E402
from cpref.assets import Registry  # noqa: E402
from cpref.common import digest, load, merge  # noqa: E402
from cpref.incidents import Desk  # noqa: E402
from cpref.placement import decide  # noqa: E402
from cpref.sync import Receiver, make_batch, make_message  # noqa: E402
from cpref.telemetry import Ingest, from_redfish  # noqa: E402

B2 = load(ROOT / "software/fixtures/b2-cases.json")
B4 = load(ROOT / "software/fixtures/b4-cases.json")
G1 = load(ROOT / "automation/fixtures/g1-cases.json")
NOW = G1["now"]


def reading(asset, watts, seq, when=NOW):
    base = {"site_id": "site-a", "asset_id": asset["asset_id"], "identity_epoch": asset["identity_epoch"],
            "installation_id": asset["installations"][-1]["installation_id"], "gateway_id": "gw-1", "epoch": 1, "seq": seq}
    point = {"signal": "input_power", "kind": "gauge", "unit": "W", "point": "p", "mapping_rev": "map-3"}
    return from_redfish({"Reading": watts, "ReadingUnits": "W", "ReadingTime": when}, point, base, when)


def proposal(asset, obs):
    p = merge(G1["base_proposal"], {
        "action_class": "maintenance.inspect", "risk": "LOW",
        "target": {"asset_id": asset["asset_id"], "identity_epoch": asset["identity_epoch"]},
        "recommendation": {"summary": "Inspect the power supply on this server", "parameter": None, "current": None, "proposed": None, "unit": None},
        "evidence": [{"ref": f"obs:{obs['seq']}", "digest": digest(obs), "observed_at": obs["event_time"], "quality": obs["quality"]}]})
    p["digest"] = digest(p)
    return p


class AcrossPackages(unittest.TestCase):
    def setUp(self):
        self.reg = Registry("site-a")
        for row in B2["expected"]:
            self.reg.expect(*row)
        self.asset = self.reg.assets[self.reg.enroll(B2["base"])["asset_id"]]
        self.reg.pass_test(self.asset["asset_id"], 1, self.asset["installations"][-1]["installation_id"], "ev")
        self.ingest = Ingest({(self.asset["asset_id"], "input_power"): "W"})
        self.gate = Gate(G1["policy"], "site-a")

    def local(self):
        return merge(G1["base_local"], {"identity_epoch": self.asset["identity_epoch"], "value": None})

    def test_normal_case(self):
        """Enrolled unit, good reading, incident, proposal, human decision, repair, verification."""
        obs = reading(self.asset, 640, 1)
        self.assertEqual(self.ingest.accept(obs), "STORED_GOOD")
        desk = Desk("site-a")
        inc = desk.alarm(self.asset["asset_id"], 1, "power.supply_fault", "SEV3", NOW)
        p = proposal(self.asset, obs)
        self.assertEqual(self.gate.submit(G1["callers"]["agent"], p, self.local(), NOW)["state"], "PENDING_APPROVAL")
        got = self.gate.decide(G1["callers"]["operator"], {
            "schema": "cp.approval/1.0", "proposal_id": p["proposal_id"], "proposal_digest": p["digest"],
            "decision": "APPROVE", "reason": "inspection is due", "decided_at": NOW}, self.local(), NOW)
        self.assertEqual(got["state"], "HUMAN_AUTHORISED")
        self.assertEqual(desk.incidents[inc]["state"], "OPEN")      # an approval repairs nothing
        w = desk.order(self.asset["asset_id"], 1, p["recommendation"]["summary"], "human-op", inc)
        desk.approve_access(w, "human-lead", "human", NOW, "2027-01-15T12:00:00Z")
        desk.start(w, "tech-1", NOW)
        desk.finish(w, "tech-1", [{"ref": "photo", "digest": "sha256:" + "1" * 64}], NOW)
        desk.alarm(self.asset["asset_id"], 1, "power.supply_fault", "SEV3", NOW, "CLEAR")
        self.assertEqual(desk.verify(w, "human-lead", True, NOW), "VERIFIED")

    def test_failure_case(self):
        """The mainboard is replaced during a partition. Nothing aimed at the old identity survives."""
        old = self.asset["credentials"][0]["credential_id"]
        stale_proposal = proposal(self.asset, reading(self.asset, 640, 1))
        case = next(c for c in B2["cases"] if c["id"] == "B2-06")
        self.reg.enroll(merge(B2["base"], {"request_id": "r2", "observed_at": NOW, **case["patch"]}))
        self.assertEqual(self.asset["identity_epoch"], 2)
        self.assertIsNone(self.reg.authenticate(old))                                           # B2
        site = Receiver("site-a", "fleet.intent", 1)
        site.register_asset(self.asset["asset_id"], self.asset["identity_epoch"])
        m = make_message("site-a", "fleet.intent", 1, 1, NOW, "intent.desired_state", {
            "object": "firmware", "base_rev": 0, "rev": 1, "not_after": "2027-01-20T00:00:00Z", "spec": {},
            "asset_id": self.asset["asset_id"], "identity_epoch": 1})
        got = site.receive(make_batch([m], 0, "b"), "site-a", NOW)
        self.assertEqual(got["results"][0]["disposition"], "IDENTITY_CHANGED")                  # B1
        self.assertEqual(self.gate.submit(G1["callers"]["agent"], stale_proposal, self.local(), NOW)["codes"],
                         ["IDENTITY_CHANGED"])                                                  # G1
        nodes = [merge(n, {"state": "HELD"}) for n in B4["snapshot"]["nodes"]]
        waiting = decide(B4["requests"]["cpu"], {**B4["snapshot"], "nodes": nodes}, B4["now"])
        self.assertEqual((waiting["decision"], waiting["reasons"]), ("DEFER", ["NODE_NOT_IN_SERVICE"]))   # B4

    def test_tenant_has_no_way_to_propose_or_approve(self):
        tenant = {"id": "t-1", "kind": "tenant", "roles": [], "sites": [], "local_session": False}
        p = proposal(self.asset, reading(self.asset, 640, 1))
        got = self.gate.submit(tenant, p, self.local(), NOW)
        self.assertEqual(got["codes"], ["SITE_SCOPE", "AUTHOR_MISMATCH"])


if __name__ == "__main__":
    unittest.main()
