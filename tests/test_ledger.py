import copy
import unittest

from tools import ledger

CTX = ledger.load_context()
EX = ledger.ROOT / "requirements/examples"


def codes(doc):
    return {f[1] for f in ledger.check_records(doc["records"], CTX) if f[0] == "error"}


class Ledger(unittest.TestCase):
    def test_valid_traces_pass(self):
        for name in ("service-loss", "hardware-replacement"):
            doc = ledger.load_json(EX / f"{name}.json")
            self.assertEqual([], [f for f in ledger.schema_findings(doc) if f[0] == "error"])
            self.assertEqual(set(), codes(doc), name)

    def test_defects_are_each_flagged(self):
        doc = ledger.load_json(EX / "defects.json")
        self.assertEqual({"L010", "L011", "L012", "L013", "L017", "L018", "L019"}, codes(doc))

    def test_revision_bump_invalidates_old_acceptance(self):
        doc = ledger.load_json(EX / "service-loss.json")
        doc["records"][0]["rev"] = 2
        self.assertLessEqual({"L011", "L013", "L014", "L016"}, codes(doc))

    def test_impact_is_transitive(self):
        records = ledger.load_json(EX / "service-loss.json")["records"]
        self.assertEqual(["REQ-N1-901", "VER-B1-901", "VER-N1-901"], ledger.impact(records, "REQ-B1-901"))

    def test_rejection_blocks_acceptance(self):
        doc = ledger.load_json(EX / "service-loss.json")
        extra = copy.deepcopy(doc["records"][4])
        extra.update(id="REV-B1-903", reviewer="reviewer-c", disposition="reject")
        doc["records"].append(extra)
        self.assertIn("L021", codes(doc))

    def test_schema_rejects_statement_without_shall(self):
        doc = ledger.load_json(EX / "service-loss.json")
        doc["records"][0]["statement"] = "The site should serve."
        self.assertTrue(ledger.schema_findings(doc))

    def test_private_link_is_found(self):
        import tempfile
        with tempfile.NamedTemporaryFile("w", suffix=".md") as f:
            f.write("https://drive.google" + ".com/file/d/abc")
            f.flush()
            self.assertTrue(ledger.private_findings([f.name]))


class Architecture(unittest.TestCase):
    def setUp(self):
        self.components = ledger.load_json(ledger.ROOT / "architecture/components.json")
        self.interfaces = ledger.load_json(ledger.ROOT / "architecture/interfaces.json")

    def test_registry_is_clean(self):
        self.assertEqual([], ledger.check_architecture(self.components, self.interfaces))

    def test_remote_or_software_safety_owner_is_rejected(self):
        for owner in ("CMP-FLEET", "CMP-FACILITY-CTRL"):
            changed = copy.deepcopy(self.interfaces)
            changed["safety_actions"][4]["local_owner"] = owner
            self.assertIn("I010", {f[1] for f in ledger.check_architecture(self.components, changed)})

    def test_wrong_coolant_connector_and_environment_fail(self):
        port = dict(next(i for i in self.interfaces["interfaces"] if i["id"] == "IF-FLUID-01"))
        port["must_match"] = {"coupling": "type-X", "fluid": "PG25", "max_pressure_kpa": 350}
        good = {"interface": "IF-FLUID-01", "interface_rev": 1, "qualified_environments": ["ENV-EARTH-EDGE"],
                "properties": dict(port["must_match"])}
        self.assertTrue(ledger.substitution(good, "ENV-EARTH-EDGE", port)[0])
        self.assertFalse(ledger.substitution(good, "ENV-SUBSEA", port)[0])
        bad = {**good, "properties": {**good["properties"], "coupling": "type-Y"}}
        self.assertFalse(ledger.substitution(bad, "ENV-EARTH-EDGE", port)[0])

    def test_unspecified_port_blocks_everything(self):
        port = next(i for i in self.interfaces["interfaces"] if i["id"] == "IF-FLUID-01")
        self.assertFalse(ledger.substitution({"interface": port["id"], "interface_rev": 1,
                                              "qualified_environments": ["ENV-EARTH-EDGE"]}, "ENV-EARTH-EDGE", port)[0])
