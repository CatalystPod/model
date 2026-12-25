import contextlib
import io
import math
import itertools
import pathlib
import sys
import unittest
from dataclasses import replace

AREA = pathlib.Path(__file__).resolve().parent.parent/"space"
sys.path.insert(0, str(AREA/"models"))

import l1_tradeoff as l1
import l2_budgets as l2
import l3_energy_thermal as l3
import l4_upsets as l4
import l5_autonomy as au
import l5_links as l5


class L1(unittest.TestCase):
    def test_breakeven_reduction_zeroes_net(self):
        p = l1.Payload()
        need, _ = l1.breakeven_reduction(l1.M2, p)
        saved = need*l1.M2.raw_gb_day*365.25*(l1.M2.dl_cost_gb + l1.M2.ground_cost_gb)
        self.assertAlmostEqual(saved, p.annual + l1.discard_loss(l1.M2), places=3)

    def test_false_discard_limit_zeroes_net(self):
        p = l1.Payload()
        lim = l1.false_discard_limit(l1.M2, p)
        self.assertAlmostEqual(l1.net_annual(replace(l1.M2, false_discard=lim), p), 0, delta=1)
        v = l1.discard_value_limit(l1.M2, p)
        self.assertAlmostEqual(l1.net_annual(replace(l1.M2, value_gb=v), p), 0, delta=1)

    def test_launch_price_round_trip(self):
        self.assertAlmostEqual(l1.launch_only_kwh(l1.launch_price_limit(0.3)), 0.3, places=9)

    def test_payload_uses_l2_mass_l3_duty_and_l5_capacity(self):
        self.assertAlmostEqual(l2.mass()["allocated"], l1.Payload().mass_kg, delta=0.5)
        lo, hi = l3.duty_range(l3.Craft(), l3.HOT)
        self.assertLessEqual(l1.Payload().duty, hi)
        self.assertAlmostEqual(l5.Link().capacity_day, l1.M1.cap_gb_day)
        self.assertAlmostEqual(25/(l5.Link().pass_gb/l5.Link().pass_min), l1.M1.dl_cost_gb, delta=0.05)


class L3(unittest.TestCase):
    def test_period_and_eclipse(self):
        self.assertAlmostEqual(l3.period_s(550)/60, 95.5, delta=0.3)
        r = l3.RE + 550e3
        self.assertAlmostEqual(l3.eclipse_fraction(550, 0), math.asin(l3.RE/r)/math.pi, places=9)
        self.assertEqual(l3.eclipse_fraction(550, 80), 0.0)

    def test_heat_closes_and_soc_is_periodic(self):
        for e in l3.CASES:
            for d in (0.0, 0.4, 0.8):
                r = l3.simulate(l3.Craft(), e, d)
                self.assertLess(abs(r["heat_residual"]), 0.005, (e.name, d))
                self.assertLess(abs(r["soc_drift"]), 0.02)

    def test_steady_state_matches_closed_form(self):
        c = l3.Craft()
        r = l3.simulate(c, l3.HOT, 1.0, orbits=30)
        q = (c.bus_w + c.compute_w)*(1 + c.conv_loss)
        tr = ((q + l3.env_load(c, l3.HOT, True))/(c.eps*l3.SIGMA*c.rad_m2))**0.25
        self.assertAlmostEqual(r["t_pay_max"], tr + q/c.g_link - 273.15, delta=0.1)

    def test_eclipse_depth_matches_hand_balance(self):
        c = l3.Craft()
        r = l3.simulate(c, l3.EOL, 0.3)
        wh = (c.bus_w + c.idle*c.compute_w)*(1 + c.conv_loss)/c.eta_dis*r["eclipse"]*l3.period_s(550)/3600
        self.assertAlmostEqual(1 - r["soc_min"], wh/(c.batt_wh*l3.EOL.batt), delta=0.003)

    def test_time_step_independence(self):
        a = l3.simulate(l3.Craft(), l3.EOL, 0.6, dt=30)
        b = l3.simulate(l3.Craft(), l3.EOL, 0.6, dt=5)
        self.assertAlmostEqual(a["t_pay_max"], b["t_pay_max"], delta=0.3)
        self.assertAlmostEqual(a["soc_min"], b["soc_min"], delta=0.005)

    def test_infeasible_duty_is_flagged(self):
        r = l3.simulate(l3.Craft(), l3.EOL, 1.0)
        self.assertIn("depth of discharge", r["why"])
        self.assertIn("over-temperature", r["why"])

    def test_lower_bound(self):
        self.assertAlmostEqual(l3.radiator_lower_bound(1000, 26.85, 1.0), 1000/459.3, delta=0.001)
        # no feasible simulated case beats the bound at its own peak radiator temperature
        c = l3.Craft()
        for e in l3.CASES:
            r = l3.simulate(c, e, 0.4)
            hot = max(h[5] for h in r["hist"])
            self.assertGreaterEqual(c.rad_m2, l3.radiator_lower_bound(r["heat_mean_w"], hot, c.eps))


class L4(unittest.TestCase):
    def test_double_error_scales_with_scrub(self):
        a, b = l4.double_error_day(64, 1e-8, 3600), l4.double_error_day(64, 1e-8, 7200)
        self.assertAlmostEqual(b/a, 2, places=6)

    def test_small_and_exact_forms_agree(self):
        mu = 72*1e-3
        exact = 1 - math.exp(-mu)*(1 + mu)
        self.assertAlmostEqual(l4.double_error_day(8e-9, 1e-3, l4.DAY), exact, places=12)


class L5(unittest.TestCase):
    def test_volume_closes_after_two_missed(self):
        r = l5.run(l5.Link(), missed=(6, 7), days=10)
        self.assertAlmostEqual(r["residual"], 0, places=6)
        self.assertEqual(r["lost"], 0)
        self.assertIsNotNone(r["passes_to_clear"])
        # hand check: backlog 2.g cleared at (pass - g) per pass
        g = 101/6
        self.assertEqual(r["passes_to_clear"], math.ceil(2*g/(l5.Link().pass_gb - g)))

    def test_overload_never_clears(self):
        self.assertIsNone(l5.run(l5.Link(gen_gb_day=200.0), missed=(6, 7), days=10)["passes_to_clear"])

    def test_fspl(self):
        d, f = 1815e3, 8.2e9
        self.assertAlmostEqual(l5.fspl_db(d/1e3, f/1e9), 20*math.log10(4*math.pi*d*f/299792458), delta=0.01)


class Autonomy(unittest.TestCase):
    K = b"test-only"

    def cmd(self, n=1, nb=0, ex=100, zone="payload", key=None, asset="u1"):
        return au.sign(au.Command(asset, n, nb, ex, zone, "x"), key or self.K)

    def test_command_rules(self):
        r = au.Receiver(self.K, "u1", {})
        self.assertEqual(r.accept(self.cmd(1), 50), "accept")
        self.assertEqual(r.accept(self.cmd(1), 51), "reject: replay")
        self.assertEqual(r.accept(self.cmd(2), 101), "reject: stale")
        self.assertEqual(r.accept(self.cmd(2, zone="flight"), 50), "reject: address")
        self.assertEqual(r.accept(self.cmd(2, asset="u2"), 50), "reject: address")
        self.assertEqual(r.accept(self.cmd(2, key=b"other"), 50), "reject: authentication")
        self.assertEqual(r.accept(replace(self.cmd(2), expires=1e9), 50), "reject: authentication")
        self.assertEqual(r.accept(self.cmd(2, nb=60), 50), "reject: early")
        self.assertEqual(r.nv["counter"], 1)
        r.clock_error_s = 60                    # drifted clock rejects a command that may be stale
        self.assertEqual(r.accept(self.cmd(2), 50), "reject: stale")

    def test_unknown_time_fails_closed(self):
        nan = float("nan")
        r = au.Receiver(self.K, "u1", {})
        self.assertEqual(r.accept(self.cmd(1), nan), "reject: time invalid")
        for bad in (nan, float("inf"), -5.0):
            r.clock_error_s = bad
            self.assertEqual(r.accept(self.cmd(1), 50), "reject: time invalid")

    def test_reset_does_not_reopen_replay(self):
        nv = {}
        self.assertEqual(au.Receiver(self.K, "u1", nv).accept(self.cmd(1), 50), "accept")
        self.assertEqual(au.Receiver(self.K, "u1", nv).accept(self.cmd(1), 50), "reject: replay")

    def test_single_update_recovers(self):
        for q in (au.GOOD, au.BAD, au.HANGS):
            for cut in (None, *range(au.UPDATE_STEPS)):
                st = au.Store()
                try:
                    au.update(st, 2, q, cut)
                except au.PowerCut:
                    pass
                run = au.boot(st)
                self.assertEqual(run, "B" if (q == au.GOOD and cut is None) else "A", (q, cut))
                self.assertEqual(au.boot(st), run)

    def test_every_sequence_of_three_updates(self):
        """Any version, image, power cut, and boot or no boot between updates."""
        one = list(itertools.product((1, 3, 4, 6), (au.GOOD, au.BAD, au.HANGS), (None, 0, 1, 2, 3), (True, False)))
        for seq in itertools.product(one, one[::7], one[::11]):
            st = au.Store(slots={"A": (4, au.GOOD), "B": (3, au.GOOD)}, floor=3)
            floor = st.floor
            for v, q, cut, reboot in seq:
                try:
                    au.update(st, v, q, cut)
                except au.PowerCut:
                    reboot = True
                if reboot:
                    au.boot(st)
                self.assertGreaterEqual(st.floor, floor)
                floor = st.floor
            run = au.boot(st)
            self.assertIn(run, ("A", "B"), seq)
            self.assertEqual(st.slots[run][1], au.GOOD, seq)
            self.assertGreaterEqual(st.slots[run][0], st.floor, seq)

    def test_second_update_cannot_ride_a_pending_trial(self):
        st = au.Store(slots={"A": (5, au.GOOD), "B": (4, au.GOOD)}, floor=4)
        au.update(st, 6, au.GOOD)
        au.update(st, 1, au.GOOD)               # below the floor, before any reboot
        self.assertEqual(au.boot(st), "A")

    def test_retained_image_used_before_recovery(self):
        st = au.Store()
        au.update(st, 9, au.GOOD)               # skips versions
        self.assertEqual(au.boot(st), "B")
        st.slots["B"] = (9, au.BAD)             # later corruption of the running image
        self.assertEqual(au.boot(st), "A")
        st.slots["A"] = (1, au.BAD)
        self.assertEqual(au.boot(st), "recovery")

    def test_rollback_refused(self):
        st = au.Store(floor=5, slots={"A": (5, au.GOOD), "B": (5, au.GOOD)})
        au.update(st, 3, au.GOOD)
        self.assertEqual(st.trial, "")


class Records(unittest.TestCase):
    """The committed result files are what the documents quote. They must regenerate exactly."""

    def test_results_match(self):
        for mod in (l1, l2, l3, l4, l5):
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                mod.main()
            ref = AREA/"models"/"results"/(mod.__name__ + ".txt")
            self.assertEqual(buf.getvalue(), ref.read_text(), mod.__name__)


if __name__ == "__main__":
    unittest.main()
