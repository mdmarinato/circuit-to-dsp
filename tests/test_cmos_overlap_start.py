"""Independently compare integral two-stage per-device Cgd in ngspice."""
from dataclasses import replace
import unittest

import numpy as np

from circuit2vult.cmos_overlap_start import (
    EffectiveOverlap, OverlapStartup, initialize_overlap, overlap_capacitance_matrix, step_overlap,
)
from circuit2vult.cmos_two_stage_start import StartHistory
from test_cmos_two_stage_start import DECK, FIXTURE, crossings
from test_mos_level1_bounds import run_owned_spice

# Same original authored (not Sandia) graph/values and explicit W/L. Add
# literal F/m coefficients to the four models; no solver code emits this deck.
# Effective Cgd values (W times CGDO): 18, 12, 16 and 11.1 pF.
MODEL = OverlapStartup(FIXTURE, EffectiveOverlap(18e-12,12e-12,16e-12,11.1e-12))
OVERLAP_DECK = (DECK.replace("VTO=-.83 KP=.0024 LAMBDA=.03 IS=1e-30)",
                             "VTO=-.83 KP=.0024 LAMBDA=.03 IS=1e-30 CGDO=300n)")
                    .replace("VTO=.75 KP=.0025 LAMBDA=.04 IS=1e-30)",
                             "VTO=.75 KP=.0025 LAMBDA=.04 IS=1e-30 CGDO=150n)")
                    .replace("VTO=-.87 KP=.0025 LAMBDA=.03 IS=1e-30)",
                             "VTO=-.87 KP=.0025 LAMBDA=.03 IS=1e-30 CGDO=250n)")
                    .replace("VTO=.81 KP=.0026 LAMBDA=.04 IS=1e-30)",
                             "VTO=.81 KP=.0026 LAMBDA=.04 IS=1e-30 CGDO=150n)"))


def reference(mode, deck=OVERLAP_DECK):
    zero = mode is StartHistory.ZERO_EXTERNAL_CHARGE
    t,a,b,tm,inp = run_owned_spice(deck.format(ic=" IC=0" if zero else "",uic=" UIC" if zero else ""),
                                   "v(stage1) v(out) v(timing) v(gate1)")
    if not np.isfinite([t,a,b,tm,inp]).all() or not np.all(np.diff(t)>0) or t[-1] < 17.999e-6:
        raise AssertionError("Incomplete reference through 18 µs.")
    return t,np.array([a,b,tm,inp])


def measure(model, mode, step_s, stop_s=18e-6):
    steps = int(round(stop_s/step_s))
    grid = np.arange(steps+1)*step_s
    v = initialize_overlap(model,mode)
    samples = [v]
    residual = closure = overlap_closure = 0.
    for _ in grid[1:]:
        s = step_overlap(model,v,step_s)
        residual = max(residual,*map(abs,s.residuals_a))
        closure = max(closure,abs(sum(s.charge_c)))
        overlap_closure = max(overlap_closure,*(abs(a+b) for a,b in s.overlap_pairs_c))
        samples.append(s.nodes_v)
        v = s.nodes_v
    return grid,np.array(samples).T,residual,closure,overlap_closure


class CMOSOverlapStartTest(unittest.TestCase):
    def test_explicit_pair_stamp_includes_private_input_node(self):
        m = overlap_capacitance_matrix(MODEL)
        np.testing.assert_allclose(m, np.array([[277.1,-27.1,0.,-30.],
                                                [-27.1,557.1,-100.,0.],
                                                [0.,-100.,100.,0.],
                                                [-30.,0.,0.,30.]])*1e-12, atol=1e-24,rtol=0.)
        np.testing.assert_allclose(m @ np.ones(4), [220e-12,430e-12,0.,0.], atol=1e-24,rtol=0.)
        wrong_sign = abs(m)
        self.assertGreater(float((wrong_sign @ np.ones(4))[-1]), 50e-12)
        with self.assertRaises(ValueError):
            initialize_overlap(replace(MODEL,overlap=EffectiveOverlap(-1e-12,0.,0.,0.)),
                               StartHistory.ZERO_EXTERNAL_CHARGE)
        for state in ((0.,3.301,0.,0.),(-.001,0.,0.,0.)):
            with self.assertRaises(ValueError):
                step_overlap(MODEL,state,1e-9)

    def test_cold_trace_and_operating_point_with_declared_model_cgdo(self):
        op = StartHistory.OPERATING_POINT
        cold = StartHistory.ZERO_EXTERNAL_CHARGE
        for mode, dt in ((op,2e-9),(cold,.2e-9)):
            with self.subTest(mode=mode):
                t,y = reference(mode)
                g,v,r,k,pairs = measure(MODEL,mode,dt)
                expected = np.array([np.interp(g[1:],t,n) for n in y])
                self.assertLess(float(np.max(np.abs(v[:,1:]-expected))),.004)
                self.assertLess(r,5.01e-11)
                self.assertLess(k,1e-23)
                self.assertEqual(pairs,0.)
                if mode is op:
                    self.assertLess(float(np.max(np.ptp(v,axis=1))),1e-8)
                else:
                    self.assertGreater(float(np.max(np.abs(v[2]-v[3]))),2.)
                    expected_edges = crossings(t,y[1])
                    self.assertEqual(len(expected_edges),1)
                    np.testing.assert_allclose(crossings(g,v[1]),expected_edges,atol=2e-9,rtol=0.)
                    # Hold everything except CGDO fixed in the independently
                    # authored simulator; omitting it should be detectable.
                    tm,ym = reference(cold,DECK)
                    self.assertGreater(float(np.max(np.abs(y[1]-np.interp(t,tm,ym[1])))),3.)
                    self.assertEqual(len(crossings(tm,ym[1])),2)
                    omitted = replace(MODEL,overlap=EffectiveOverlap(0.,0.,0.,0.))
                    mut_t,mut_v,*_ = measure(omitted,cold,1e-9,6e-6)
                    self.assertGreater(float(np.max(np.abs(mut_v[1,1:]-np.interp(mut_t[1:],t,y[1])))),3.)
