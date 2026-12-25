"""Epics F and H: one normal case and one failure traced across package boundaries.

Synthetic only. Each trace starts at a requirement and ends at the evidence that
an engineer would open. It shows that the packages fit together, not that
hardware works.
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for d in ("electronics", "digital-twin"):
    sys.path.insert(0, str(ROOT / d))
from elec import control, production, signals  # noqa: E402
from twin import api, graph as g, reconcile as rc  # noqa: E402

REC = g.load(ROOT / "digital-twin/fixtures/site01.json")["records"]
TT = "cp:pos:s01.c01.cool.tt101"
NOW = "2027-03-05T12:00:01Z"
CHANNEL = {"lo": 0, "hi": 50, "unit": "Cel", "stale_ms": 1300, "max_disagreement": 1,
           "calibration": {"range": [0, 50], "points": [[4, 0], [20, 50]], "tolerance": 0.1}}


def reading(ma):
    """F2 assessment wrapped in the gateway's observation fields."""
    q = signals.assess(CHANNEL, None if ma is None else {"t_ms": 9000, "ma": ma}, 10000)
    return {"asset": "cp:ser:u-rtd-2", "signal": "supply_water_temperature", "event_time": "2027-03-05T12:00:00Z", "ingest_time": "2027-03-05T12:00:00Z",
            "source": "cp:str:s01.tt101.temp", "sequence": 4, "calibration_revision": "cal-7", **q}


def running():
    tab, st = control.load(), None
    st = control.initial(tab)
    for ev, who in [("power_on", "field_device"), ("self_test_pass", "plc"), ("sensors_good", "plc"), ("start_authorised", "local_operator")]:
        st, _ = control.step(tab, st, ev, who)
    return tab, st


class EpicF(unittest.TestCase):
    def test_normal_reading_reaches_display_and_controller_stays_in_auto(self):
        o = reading(12.0)
        self.assertEqual((o["value"], o["quality"]), (25.0, "good"))                          # F2
        tab, st = running()
        self.assertEqual(control.step(tab, st, "sensors_good", "plc")[0]["state"], "RUN_AUTO")  # F5
        shown = rc.stream_state(REC, TT, [o], NOW, 60)                                       # H1, H4
        self.assertEqual((shown["state"], shown["value"], shown["serial"]), ("measured", 25.0, "cp:ser:u-rtd-2"))

    def test_broken_wire_gives_no_value_falls_back_and_cannot_be_overridden_remotely(self):
        o = reading(0.0)
        self.assertEqual((o["value"], o["quality"], o["reason"]), (None, "bad", "open_circuit"))
        tab, st = running()
        st, rec = control.step(tab, st, "sensors_bad", "plc")
        self.assertEqual((st["state"], rec["id"]), ("FALLBACK", "T06"))
        self.assertEqual(control.step(tab, st, "start_authorised", "ai_agent")[1]["result"], "rejected")
        self.assertEqual(rc.stream_state(REC, TT, [o], NOW, 60)["state"], "bad")

    def test_released_board_revision_and_firmware_agree_between_factory_and_graph(self):
        d = json.loads((ROOT / "electronics/data/board_traveller.json").read_text())           # F4
        self.assertEqual(production.release_blocks(d["board"], d["fixtures"], d["limits"], d["registry"]), [])
        rel = next(r for r in g.current(REC).values() if r["id"] == d["board"]["records"][-2]["release"])
        self.assertIn(d["board"]["design_revision"], rel["compatible_revisions"])              # F3, H1


class EpicH(unittest.TestCase):
    def test_requirement_to_installed_serial_reading_and_model(self):
        row, = g.requirement_to_telemetry(REC, "REQ-SYN-001@1", NOW)
        self.assertEqual((row["position"], row["serial"], row["as_built"]), (TT, "cp:ser:u-rtd-2", "cp:rev:SYN-RTD/B"))
        nodes, _ = g.split(g.current(REC))
        kinds = {t: nodes[t]["evidence_class"] for t in row["tests"]}
        self.assertEqual(kinds["cp:sim:loop-s2"], "simulated")
        self.assertEqual(rc.model_state(REC, "cp:sim:loop-s2", NOW)["state"], "model_uncorrelated")
        self.assertEqual(rc.stream_state(REC, row["position"], [reading(12.0)], NOW, 60)["serial"], row["serial"])

    def test_report_from_removed_serial_is_shown_as_conflict_and_cannot_be_corrected_through_the_twin(self):
        shown = rc.stream_state(REC, TT, [{**reading(12.0), "asset": "cp:ser:u-rtd-1"}], NOW, 60)
        self.assertEqual((shown["state"], shown["value"]), ("identity_conflict", None))
        self.assertEqual(api.handle(REC, "PATCH", "/twin/" + TT)[0], 405)


if __name__ == "__main__":
    unittest.main()
