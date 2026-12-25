import contextlib
import io
import math
import pathlib
import sys
import unittest
from dataclasses import replace

AREA = pathlib.Path(__file__).resolve().parent.parent/"subsea"
sys.path.insert(0, str(AREA/"models"))

import k1_breakeven as k1
import k3_heat as k3


class K1(unittest.TestCase):
    def test_breakeven_is_a_root(self):
        p = k1.favourable(k1.P(it_kw=1000.0))
        f = k1.breakeven(p)
        self.assertAlmostEqual(k1.total(k1.subsea(p, f)), k1.total(k1.coastal(p)), delta=1)

    def test_parity_capex_is_a_root(self):
        for case in (k1.CASE_1, k1.CASE_2):
            p = k1.P(**case)
            q = replace(p, land_capex=k1.parity_land_capex(p))
            self.assertAlmostEqual(k1.total(k1.subsea(q, q.f_min)), k1.total(k1.coastal(q)), delta=1)

    def test_optimism_is_a_root(self):
        p = k1.P(it_kw=1000.0)
        q = k1.favourable(p, k1.optimism_needed(p))
        self.assertAlmostEqual(k1.total(k1.subsea(q, q.f_min)), k1.total(k1.coastal(q)), delta=10)

    def test_crf(self):
        self.assertAlmostEqual(sum(k1.crf(.09, 20)/1.09**n for n in range(1, 21)), 1, places=12)

    def test_longer_outage_lowers_breakeven(self):
        p = k1.favourable(k1.P())
        self.assertLess(k1.breakeven(replace(p, **k1.CASE_2)), k1.breakeven(replace(p, **k1.CASE_1)))


class K3(unittest.TestCase):
    def test_heat_reconciles(self):
        m = k3.Module()
        for c, p in zip(k3.CASES, k3.PUMPED_STATES):
            w = k3.wall_exchange(m, c)
            self.assertAlmostEqual(w["residual_kw"], 0, places=6)
            self.assertAlmostEqual(w["q_kw"], m.it_kw + w["aux_kw"], places=6)
            r = k3.pumped(m, c, p)
            self.assertAlmostEqual(r["q_kw"], r["q_out_kw"], places=6)
            self.assertAlmostEqual(r["q_kw"], m.it_kw + r["aux_kw"], places=6)

    def test_film_solution(self):
        m, c = k3.Module(), k3.CASES[3]
        w = k3.wall_exchange(m, c)
        flux = w["q_kw"]*1e3/(m.area_per_kw*m.it_kw)
        self.assertAlmostEqual(k3.h_natural(w["film_k"], m.d_char)*w["film_k"], flux, delta=0.01)

    def test_correlation_magnitudes(self):
        # Churchill-Bernstein against Hilpert at Re = 1e5 (C=0.027, m=0.805, Pr^1/3)
        d = 1.0
        u = 1e5*k3.W.nu/d
        hil = 0.027*(1e5)**0.805*k3.W.pr**(1/3)*k3.W.k/d
        self.assertAlmostEqual(k3.h_forced(u, d)/hil, 1, delta=0.3)

    def test_fouling_monotonic(self):
        m = k3.Module()
        t = [k3.wall_exchange(m, k3.Case("", 20, 0.1, r))["t_int"] for r in (0, 2e-3, 8e-3)]
        self.assertEqual(t, sorted(t))

    def test_mixing_units(self):
        self.assertAlmostEqual(k3.mixed_rise(k3.W.rho*k3.W.cp/1e3, 1, 1), 1)


class Tables(unittest.TestCase):
    ROOT = AREA

    def rows(self, name, header):
        lines = (self.ROOT/name).read_text().splitlines()
        i = next(k for k, x in enumerate(lines) if x.startswith(header))
        out = []
        for x in lines[i:]:
            if not x.startswith("|"):
                break
            out.append([c.strip() for c in x.strip("|").split("|")])
        return out

    def test_state_table_complete(self):
        t = self.rows("K4.md", "| State | Entry")
        self.assertEqual([r[0].split()[0] for r in t[2:]], ["S%d" % i for i in range(8)])
        for r in t[2:]:
            self.assertEqual(len(r), 5)
            self.assertTrue(all(r), r)

    def test_load_case_matrix_complete(self):
        t = self.rows("K2.md", "| Case | Dry")
        names = " ".join(r[0] for r in t[2:])
        for need in ("Leak", "Seal ageing", "Failed retrieval"):
            self.assertIn(need, names)
        for r in t[2:]:
            self.assertEqual(len(r), 4)
            self.assertTrue(all(r), r)


class Records(unittest.TestCase):
    """The committed result files are what the documents quote. They must regenerate exactly."""

    def test_results_match(self):
        for mod in (k1, k3):
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                mod.main()
            ref = AREA/"models"/"results"/(mod.__name__ + ".txt")
            self.assertEqual(buf.getvalue(), ref.read_text(), mod.__name__)


if __name__ == "__main__":
    unittest.main()
