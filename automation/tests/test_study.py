import unittest

from cpauto import scheduling, study


class StudyCase(unittest.TestCase):
    def setUp(self):
        self.r = study.run()

    def test_supply_not_it_ceiling_limits_the_third_node(self):
        self.assertLess(study.G["it_peak_kw"], study.G["it_ceiling_kw"] * 0.9)
        nodes = {(x["path_kw"], x["reserve_fraction"]): x["nodes_at_full_power"] for x in self.r["power"]}
        self.assertEqual(nodes, {(60, 0): 3, (60, 0.1): 2, (60, 0.167): 2, (66, 0): 3, (66, 0.1): 3, (66, 0.167): 3})

    def test_placement(self):
        self.assertEqual([(x["decision"], x["reasons"]) for x in self.r["placement"]],
                         [("REJECT", ["SITE_TOO_SMALL"]), ("ADMIT", []), ("ADMIT", []), ("ADMIT", []), ("DEFER", ["NODE_NOT_IN_SERVICE"])])

    def test_dispositions_match_g3_and_globals_restored(self):
        g3 = scheduling.run()["disposition"]
        for name, d in self.r["scheduling"]["disposition"].items():
            self.assertEqual(d["disposition"], g3[name]["disposition"])
        self.assertEqual(scheduling.S["electrical_limit_kw"], 200)


if __name__ == "__main__":
    unittest.main()
