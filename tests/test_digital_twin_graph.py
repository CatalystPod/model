"""CP-H1 acceptance checks. Synthetic fixtures only."""
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1] / "digital-twin"
sys.path.insert(0, str(HERE))
from twin import graph as g, units  # noqa: E402

try:
    import jsonschema
except ImportError:
    jsonschema = None

REC = g.load(HERE / "fixtures/site01.json")["records"]
TT, RACK, PCB = "cp:pos:s01.c01.cool.tt101", "cp:ser:u-rack-1", "cp:ser:u-pcb-1"


class Reconstruction(unittest.TestCase):
    def test_base_is_valid(self):
        self.assertEqual(g.validate(REC), [])

    def test_sensor_swap(self):
        self.assertEqual(g.occupant(REC, TT, "2027-03-01T09:59:59Z"), "cp:ser:u-rtd-1")
        self.assertIsNone(g.occupant(REC, TT, "2027-03-01T10:00:00Z"))  # gap is a gap
        self.assertEqual(g.occupant(REC, TT, "2027-03-01T10:12:00Z"), "cp:ser:u-rtd-2")

    def test_late_record_is_visible_only_once_known(self):
        noon = "2027-03-01T12:00:00Z"
        self.assertEqual(g.occupant(REC, TT, noon, known_at=noon), "cp:ser:u-rtd-1")
        self.assertEqual(g.occupant(REC, TT, noon), "cp:ser:u-rtd-2")

    def test_firmware_rollback(self):
        run = lambda at: g.snapshot(REC, PCB, at)["view"]["software"]["active"]
        self.assertEqual([run(x) for x in ("2027-03-15T01:59:59Z", "2027-03-15T02:30:00Z", "2027-03-15T03:30:00Z")],
                         ["cp:rel:agg-fw/1.0.0", "cp:rel:agg-fw/1.1.0", "cp:rel:agg-fw/1.0.0"])

    def test_rack_move_carries_contents(self):
        srv = "cp:ser:u-srv-1"
        self.assertEqual(g.locate(REC, srv, "2027-03-31T00:00:00Z")["position"], "cp:pos:s01.c01.it.bay01")
        self.assertIsNone(g.locate(REC, srv, "2027-04-01T09:00:00Z")["position"])
        self.assertEqual(g.locate(REC, srv, "2027-04-02T00:00:00Z")["position"], "cp:pos:s01.c01.it.bay02")
        d = g.diff(REC, "cp:pos:s01", "2027-03-31T00:00:00Z", "2027-04-02T00:00:00Z")
        self.assertEqual([x["position"][-5:] for x in d], ["bay01", "bay02"])

    def test_requirement_to_telemetry(self):
        a, b = (g.requirement_to_telemetry(REC, "REQ-SYN-001@1", x)[0] for x in ("2027-02-01T00:00:00Z", "2027-03-02T00:00:00Z"))
        self.assertEqual((a["stream"], a["unit"]), ("cp:str:s01.tt101.temp", "Cel"))
        self.assertEqual((a["serial"], b["serial"]), ("cp:ser:u-rtd-1", "cp:ser:u-rtd-2"))
        self.assertEqual((a["as_built"], b["as_built"]), ("cp:rev:SYN-RTD/A", "cp:rev:SYN-RTD/B"))


class Rejection(unittest.TestCase):
    def test_every_invalid_fixture_reports_exactly_its_code(self):
        files = sorted((HERE / "fixtures/invalid").glob("*.json"))
        self.assertGreaterEqual(len(files), 13)
        for f in files:
            with self.subTest(f.stem):
                self.assertEqual({x[0] for x in g.validate(g.load(f)["records"])}, set(json.loads(f.read_text())["expect"]))

    def test_unit_conversion(self):
        self.assertAlmostEqual(units.convert(25, "Cel", "K"), 298.15)
        self.assertAlmostEqual(units.convert(77, "[degF]", "Cel"), 25)
        with self.assertRaises(ValueError):
            units.convert(1, "kW", "kV.A")
        with self.assertRaises(ValueError):
            units.convert(1, "psi", "Pa")


@unittest.skipIf(jsonschema is None, "jsonschema not installed")
class Schema(unittest.TestCase):
    def setUp(self):
        self.v = jsonschema.Draft202012Validator(json.loads((HERE / "schemas/graph.schema.json").read_text()))

    def test_schema_accepts_base_and_well_formed_overlays(self):
        self.v.check_schema(self.v.schema)
        for f in [HERE / "fixtures/site01.json", *(HERE / "fixtures/invalid").glob("*.json")]:
            errors = list(self.v.iter_errors(json.loads(f.read_text())))
            with self.subTest(f.stem):
                self.assertEqual(bool(errors), f.stem == "missing_unit")

    def test_schema_and_model_share_vocabulary(self):
        self.assertEqual(set(self.v.schema["$defs"]["edge"]["properties"]["type"]["enum"]), set(g.EDGES))
        self.assertEqual(set(self.v.schema["$defs"]["kind"]["enum"]), g.PHYSICAL.union(*g.KINDS.values()))

    def test_unpinned_requirement_rejected(self):
        doc = json.loads((HERE / "fixtures/site01.json").read_text())
        next(r for r in doc["records"] if r.get("type") == "satisfies")["to"] = "REQ-SYN-001"
        self.assertTrue(list(self.v.iter_errors(doc)))


if __name__ == "__main__":
    unittest.main()
