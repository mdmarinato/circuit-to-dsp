"""Check terminal signs, derivative and independent diode sweep charge."""
import unittest

import numpy as np

from circuit2vult.junction_charge import ReverseJunction
from test_mos_level1_bounds import run_owned_spice

MODEL = ReverseJunction(330e-12, .9, .52)
DECK = """Owned reverse-only diode charge; no junction forward conduction
VCM cm 0 PWL(0 0 3u 0 8u 1.1 13u 1.1)
VA anode cm 0
VK cathode cm PWL(0 .25 1u .25 6u 2.75 7u 2.75 12u .25 13u .25)
D1 anode cathode DD AREA=1
.model DD D (IS=1e-30 N=1 RS=0 CJO=330p VJ=.9 M=.52 CJSW=0 TT=0 FC=.5)
.temp 27
.options TNOM=27 METHOD=gear RELTOL=1e-8 ABSTOL=1e-13 CHGTOL=1e-17
.tran .5n 13u 0 .5n
.end
"""


def measure(deck):
    t, bias, ik, ia = run_owned_spice(deck, "v(cathode,anode) i(VK) i(VA)")
    if not np.isfinite([t, bias, ik, ia]).all() or not np.all(np.diff(t) > 0) or t[-1] < 12.999e-6:
        raise AssertionError("Expected complete ordered finite terminal traces.")

    def accumulate(flow):
        return np.r_[0., np.cumsum(np.diff(t) * .5 * (flow[:-1]+flow[1:]))]

    return t, bias, accumulate(-ik), accumulate(-ia)


class JunctionChargeTest(unittest.TestCase):
    def test_conservative_pairs_and_small_charge_increment(self):
        self.assertEqual(MODEL.charge_pair(0.), (0., 0.))
        self.assertEqual(MODEL.capacitance(0.), 330e-12)
        for bias in (0., .25, .9, 1.75, 2.75, 11.):
            qk, qa = MODEL.charge_pair(bias)
            self.assertEqual(qk+qa, 0.)
            newer = bias + 1e-10
            delta, _ = MODEL.transfer(bias, newer)
            actual = delta/(newer-bias)
            self.assertAlmostEqual(actual/MODEL.capacitance(bias), 1., delta=1e-9)
        up, _ = MODEL.transfer(.25, 2.75)
        down, _ = MODEL.transfer(2.75, .25)
        self.assertAlmostEqual(up, -down, delta=1e-23)
        self.assertAlmostEqual(MODEL.charge_pair(2.75)[0] - MODEL.charge_pair(.25)[0], up, delta=1e-23)
        for bad in (-.001, 13., float("inf"), float("nan"), True):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                MODEL.charge_pair(bad)
        for bad in ((0.,.9,.5), (330e-12,0.,.5), (330e-12,.9,1.)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                ReverseJunction(*bad)

    def test_independent_diode_charge_sweep_with_common_mode_and_mutant(self):
        t, bias, cathode, anode = measure(DECK)
        frozen = [MODEL.transfer(.25, float(v))[0] for v in bias]
        np.testing.assert_allclose(cathode, frozen, atol=1e-14, rtol=0)
        np.testing.assert_allclose(anode, -cathode, atol=1e-16, rtol=0)
        # Same bias reached on both sweeps despite a changing common mode.
        target = MODEL.transfer(.25, 1.75)[0]
        at = np.interp([4e-6, 9e-6], t, cathode)
        np.testing.assert_allclose(at, target, atol=1e-14, rtol=0)
        self.assertLess(abs(cathode[-1]), 1e-14)
        mutant, _, changed, _ = measure(DECK.replace("M=.52", "M=.15"))
        self.assertGreater(abs(float(np.interp(4e-6, mutant, changed)) - target), 3e-11)
