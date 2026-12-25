import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "reference"))
from cpref import trace_b6  # noqa: E402
from cpref.common import schema_errors  # noqa: E402
from cpref.recovery import index, violations  # noqa: E402


class B6(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = trace_b6.run()

    def test_catalog(self):
        self.assertEqual(schema_errors("service-catalog", trace_b6.CATALOG), [])
        self.assertEqual(self.r["catalog_violations"], [])

    def test_cloud_dependency_is_caught(self):
        c = copy.deepcopy(trace_b6.CATALOG)
        index(c)["identity"]["depends_on"].append("cloud-login")
        found = violations(c)
        self.assertIn("identity: essential service needs external cloud-login", found)
        self.assertIn("operator-console: essential service needs external cloud-login", found)

    def test_cycle_and_unknown_are_caught(self):
        c = copy.deepcopy(trace_b6.CATALOG)
        index(c)["host-os"]["depends_on"].append("database")
        self.assertTrue(violations(c)[0].startswith("cycle"))
        index(c)["host-os"]["depends_on"].append("ghost")
        self.assertIn("host-os: unknown dependency ghost", violations(c))

    def test_restore_order_respects_dependencies(self):
        order = [r["service"] for r in self.r["restore"]["order"]]
        services = index(trace_b6.CATALOG)
        for n, name in enumerate(order):
            for dep in services[name]["depends_on"]:
                self.assertIn(dep, order[:n])
        self.assertEqual(order[-2:], ["sync-agent", "advisory-analysis"])

    def test_all_site_services_run_without_cloud_login(self):
        self.assertEqual(len(self.r["never_need_cloud_login"]), 14)

    def test_failed_release(self):
        r = self.r["releases"]
        self.assertEqual((r["healthy"]["running"], r["never_healthy"]["running"]), ("1.5.0", "1.4.0"))
        self.assertEqual(r["never_healthy"]["schema"], 8)      # expanded schema stays; 1.4.0 can read it
        self.assertEqual(r["bad_signature"]["log"], ["SIGNATURE_REFUSED"])
        self.assertEqual(r["destructive_migration"]["log"], ["ROLLBACK_IMPOSSIBLE"])

    def test_lost_broker(self):
        by_broker, by_receiver = self.r["broker_loss"]
        self.assertEqual(len(by_broker["lost"]), 40)
        self.assertEqual((by_receiver["lost"], by_receiver["delivered"]), ([], 1000))


if __name__ == "__main__":
    unittest.main()
