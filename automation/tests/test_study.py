import unittest

from cpauto import scheduling, study


class StudyCase(unittest.TestCase):
    def setUp(self):
        self.r = study.run()

    def test_peak_exceeds_module_when_hot(self):
        rows = {x["outdoor_c"]: x for x in self.r["power"]}
        self.assertLess(rows[25]["module_kw_at_it_peak"], 40)
        self.assertGreater(rows[30]["module_kw_at_it_peak"], 40)
        self.assertEqual({x["nodes_after_reserve"] for x in rows.values()}, {2})

    def test_placement(self):
        self.assertEqual([x["decision"] for x in self.r["placement"]], ["REJECT", "ADMIT", "ADMIT", "DEFER"])

    def test_dispositions_match_g3_and_globals_restored(self):
        g3 = scheduling.run()["disposition"]
        for name, d in self.r["scheduling"]["disposition"].items():
            self.assertEqual(d["disposition"], g3[name]["disposition"])
        self.assertEqual(scheduling.S["electrical_limit_kw"], 200)


if __name__ == "__main__":
    unittest.main()
