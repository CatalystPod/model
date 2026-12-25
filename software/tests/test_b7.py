import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "reference"))
from cpref import trace_b7  # noqa: E402
from cpref.capacity import link_budget  # noqa: E402


class B7(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = trace_b7.run()

    def test_logical_redundancy_with_one_physical_path(self):
        self.assertEqual(self.r["shared_elements"]["wan"], ["duct-north"])
        self.assertEqual(self.r["shared_elements"]["control_status"], ["ups-c"])
        self.assertEqual(self.r["after_duct_north_cut"]["wan"], [])
        self.assertTrue(self.r["after_duct_north_cut"]["management"])

    def test_storage(self):
        self.assertEqual(self.r["storage"]["usable_tb"], 81.92)
        self.assertEqual(self.r["rebuild"], {"data_tb": 35.0, "hours": 3.89})

    def test_rebuild_and_burst_leave_management_whole(self):
        for state, got in self.r["leaf"].items():
            self.assertEqual(got["granted_gbps"]["management"], 1, state)
            self.assertEqual(got["guarantee_broken"], [], state)
            self.assertLessEqual(sum(got["granted_gbps"].values()), 80)
        self.assertEqual(self.r["leaf"]["one_leaf_lost_during_rebuild"]["granted_gbps"]["tenant"], 9)

    def test_uplink_loss_names_the_broken_guarantee(self):
        lost = self.r["wan"]["one_uplink_lost"]
        self.assertEqual(lost["guarantee_broken"], ["tenant_committed"])
        self.assertEqual(lost["granted_gbps"]["sync_and_alarms"], 0.05)

    def test_admission(self):
        a = self.r["admission"]
        self.assertEqual(a["normal_no_rebuild"]["decision"], "ADMIT")
        self.assertEqual(a["burst_during_rebuild"]["reasons"], ["LINK_RESERVE_EXHAUSTED"])
        self.assertIn("STORAGE_RESERVE_EXHAUSTED", a["over_usable_capacity"]["reasons"])

    def test_management_survives_any_tenant_demand(self):
        for demand in (0, 100, 10_000):
            got = link_budget(100, 0.8, [["management", 1, True], ["tenant", demand, False]])
            self.assertEqual(got["granted_gbps"]["management"], 1)


if __name__ == "__main__":
    unittest.main()
