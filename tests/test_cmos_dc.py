"""An independently authored four-MOS ngspice deck checks the DC subproblem."""
from dataclasses import replace
import unittest

import numpy as np

from circuit2vult.cmos_dc import MOSDC, TwoStageDC, solve_two_stage_dc
from test_mos_level1_bounds import run_owned_spice

# Independently authored device instances. The separate normalized fixture
# below uses beta = KP*W/L, not parameters read from the simulator deck.
DECK = """Owned asymmetric two-stage no-load CMOS DC
VDD rail 0 4.2
Mpa stage1 input rail rail MPL W=72u L=40u
Mna stage1 input 0 0 MNL W=48u L=40u
Mpb out stage1 rail rail MPR W=65u L=50u
Mnb out stage1 0 0 MNR W=75u L=50u
.model MPL PMOS (LEVEL=1 VTO=-.95 KP=.003 LAMBDA=.04 IS=1e-30)
.model MNL NMOS (LEVEL=1 VTO=.83 KP=.004 LAMBDA=.05 IS=1e-30)
.model MPR PMOS (LEVEL=1 VTO=-1.05 KP=.0041 LAMBDA=.08 IS=1e-30)
.model MNR NMOS (LEVEL=1 VTO=.78 KP=.0043 LAMBDA=.06 IS=1e-30)
Rf stage1 timing 33k
Rb input timing 82k
Ct out timing 680p
.temp 27
.options TNOM=27 RELTOL=1e-9 ABSTOL=1e-13
.op
.end
"""
FIXTURE = TwoStageDC(4.2, MOSDC(.95, .0054, .04), MOSDC(.83, .0048, .05),
                     MOSDC(1.05, .00533, .08), MOSDC(.78, .00645, .06),
                     33000., 82000., 680e-12)


def reference(deck):
    *_, vg, v1, vt, vo, supply_i = run_owned_spice(
        deck, "v(input) v(stage1) v(timing) v(out) i(VDD)")
    vals = np.array([vg, v1, vt, vo, -supply_i])
    if not np.isfinite(vals).all():
        raise AssertionError("Expected one finite operating point.")
    return vals


class TwoStageDCTest(unittest.TestCase):
    def test_no_load_equilibrium_and_external_charge_conservation(self):
        sol = solve_two_stage_dc(FIXTURE)
        actual = np.array([sol.input_v, sol.stage1_v, sol.timing_v, sol.out_v, sol.supply_current_a])
        nom = reference(DECK)
        np.testing.assert_allclose(actual[:4], nom[:4], atol=3e-6, rtol=0)
        self.assertAlmostEqual(actual[4], nom[4], delta=5e-9)
        self.assertGreater(abs(sol.out_v - sol.stage1_v), .2)
        self.assertLess(max(map(abs, sol.residuals_a)), 1e-12)
        self.assertAlmostEqual(sol.external_charge_out_c, (nom[3] - nom[2]) * 680e-12, delta=2.1e-15)
        self.assertEqual(sol.external_charge_out_c + sol.external_charge_timing_c, 0.)
        self.assertEqual(actual[0], actual[1])
        self.assertEqual(actual[1], actual[2])
        self.assertEqual(sol, solve_two_stage_dc(FIXTURE))

    def test_independent_reference_rejects_wrong_second_stage_mapping_and_load(self):
        base = reference(DECK)
        wrong_gate = reference(DECK.replace("Mpb out stage1", "Mpb out out")
                                   .replace("Mnb out stage1", "Mnb out out"))
        wrong_load = reference(DECK.replace(".op\n", "Rload out 0 1k\n.op\n"))
        self.assertGreater(abs(base[3] - wrong_gate[3]), .2)
        self.assertGreater(abs(base[3] - wrong_load[3]), .04)
        mutant = solve_two_stage_dc(replace(FIXTURE, n2=replace(FIXTURE.n2, beta_a_per_v2=.005)))
        self.assertGreater(abs(base[3] - mutant.out_v), .2)

    def test_refuses_ambiguous_or_nonphysical_bounded_numbers(self):
        for variant in (replace(FIXTURE, c_timing_f=-1e-9), replace(FIXTURE, r_bridge_ohm=0),
                        replace(FIXTURE, p2=replace(FIXTURE.p2, lambda_per_v=0)),
                        replace(FIXTURE, supply_v=2.7, p2=replace(FIXTURE.p2, threshold_v=2.),
                                n2=replace(FIXTURE.n2, threshold_v=1.))):
            with self.subTest(variant=variant), self.assertRaises(ValueError):
                solve_two_stage_dc(variant)
