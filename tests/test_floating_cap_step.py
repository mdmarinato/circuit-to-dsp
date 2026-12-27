"""Qualify a genuinely floating timing cap under distinct moving drives."""
from dataclasses import replace
from math import fsum
import unittest

import numpy as np

from circuit2vult.floating_cap_step import (
    FloatingRC, capacitance_matrix, initial_nodes_dc, step_floating_cap,
)
from test_mos_level1_bounds import run_owned_spice

# Literal reference authored independently of the solver and its stamp.
DECK = """Owned floating timing capacitor under unequal external drives
VA da 0 PWL(0 .4 1u .4 3u 3.2 8u 3.2 11u 1.2 13u 1.2)
VB db 0 PWL(0 1.1 2u 1.1 5u 2.4 7u 2.4 10u .6 13u .6)
RA da a 1800
RB db b 4700
RX a b 12000
CA a 0 180p
CB b 0 270p
CF a b 680p
.options METHOD=gear RELTOL=1e-8 ABSTOL=1e-12 CHGTOL=1e-17
.tran .5n 13u 0 .5n
.end
"""
MODEL = FloatingRC(1800., 4700., 12000., 180e-12, 270e-12, 680e-12)


def ref(deck):
    t, va, vb = run_owned_spice(deck, "v(a) v(b)")
    if not np.isfinite([t, va, vb]).all() or not np.all(np.diff(t) > 0) or t[-1] < 12.9999e-6:
        raise AssertionError("Expected continuous finite observations through 13 µs.")
    return t, va, vb


def measure(fixture, dt):
    grid = np.arange(int(round(13e-6/dt))+1)*dt
    a = np.interp(grid, [0, 1e-6, 3e-6, 8e-6, 11e-6, 13e-6], [.4,.4,3.2,3.2,1.2,1.2])
    b = np.interp(grid, [0, 2e-6, 5e-6, 7e-6, 10e-6, 13e-6], [1.1,1.1,2.4,2.4,.6,.6])
    trace, steps = [initial_nodes_dc(fixture, (.4, 1.1))], []
    for va,vb in zip(a[1:], b[1:]):
        step = step_floating_cap(fixture, trace[-1], (float(va), float(vb)), dt)
        trace.append(step.nodes_v)
        steps.append(step)
    return grid, np.asarray(trace).T, steps


class FloatingCapTest(unittest.TestCase):
    def test_sign_pair_charge_and_pure_common_mode(self):
        assert_matrix = np.array(capacitance_matrix(MODEL))
        np.testing.assert_allclose(assert_matrix, [[860e-12,-680e-12],[-680e-12,950e-12]],
                                   rtol=1e-14, atol=0.)
        np.testing.assert_allclose(assert_matrix @ np.ones(2), [180e-12,270e-12], atol=1e-24, rtol=0)
        pure = replace(MODEL, c_a_ground_f=0., c_b_ground_f=0.)
        step = step_floating_cap(pure, (.2,.2), (.9,.9), 5e-9)
        np.testing.assert_allclose(step.nodes_v, [.9,.9], atol=2e-14, rtol=0.)
        self.assertLess(abs(step.floating_charge_c[0]), 1e-23)
        self.assertEqual(sum(step.floating_charge_c), 0.)
        # A positive off-diagonal would falsely create charge in common mode.
        wrong_sign = np.abs(np.array(capacitance_matrix(pure)))
        self.assertGreater(float(np.min(wrong_sign @ np.array([.7,.7]))), 9e-10)

    def test_both_nodes_converge_and_shunt_replacement_is_detected(self):
        t, va, vb = ref(DECK)
        t_bad, sa, sb = ref(DECK.replace("CF a b 680p", "CF a 0 680p"))
        errors = []
        for dt in (4e-9, 2e-9):
            grid, trace, steps = measure(MODEL, dt)
            want = np.array([np.interp(grid,t,va), np.interp(grid,t,vb)])
            suspect = np.array([np.interp(grid,t_bad,sa), np.interp(grid,t_bad,sb)])
            errors.append(float(np.max(np.abs(trace-want))))
            self.assertLess(errors[-1], .005)
            self.assertGreater(float(np.max(np.abs(trace-suspect))), .4)
            np.testing.assert_allclose(trace[:,0], [va[0],vb[0]], atol=1e-8, rtol=0.)
            for step in steps:
                self.assertLess(max(map(abs, step.residuals_a)), 1e-10)
                self.assertLess(abs(sum(step.node_charge_c)), 1e-24)
                self.assertEqual(sum(step.floating_charge_c), 0.)
            change = trace[:,-1]-trace[:,0]
            q = np.array([fsum(s.node_charge_c[i] for s in steps) for i in (0,1)])
            np.testing.assert_allclose(q, np.array(capacitance_matrix(MODEL)) @ change, atol=1e-22, rtol=0.)
            np.testing.assert_allclose(q, [dt*fsum(s.conductive_into_nodes_a[i] for s in steps)
                                           for i in (0,1)], atol=1e-21, rtol=0.)
        self.assertLess(errors[1], errors[0]*.6)

    def test_invalid_capacitor_or_state_is_refused(self):
        for mutant in (replace(MODEL, c_a_b_f=-1e-12), replace(MODEL, bridge_ohm=0.),
                       replace(MODEL, c_a_b_f=0., c_a_ground_f=0., c_b_ground_f=0.)):
            with self.subTest(mutant=mutant), self.assertRaises(ValueError):
                initial_nodes_dc(mutant,(1.,2.))
        for v, ts in (((1.,float("nan")),2e-9), ((1.,2.),0.)):
            with self.assertRaises(ValueError):
                step_floating_cap(MODEL,v,(1.,2.),ts)
