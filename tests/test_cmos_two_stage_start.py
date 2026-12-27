"""An independently authored four-MOS switched transient with two histories."""
from math import fsum
import unittest

import numpy as np

from circuit2vult.cmos_dc import MOSDC, TwoStageDC
from circuit2vult.cmos_two_stage_start import IdealStartup, StartHistory, initialize_ideal_start, step_ideal_start
from test_mos_level1_bounds import run_owned_spice

DECK = """Owned idealized four-MOS transient; no intrinsic device parasitics
VDD rail 0 3.3
MP1 stage1 gate1 rail rail P1 W=60u L=40u
MN1 stage1 gate1 0 0 N1 W=80u L=40u
MP2 out stage1 rail rail P2 W=64u L=40u
MN2 out stage1 0 0 N2 W=74u L=40u
.model P1 PMOS (LEVEL=1 VTO=-.83 KP=.0024 LAMBDA=.03 IS=1e-30)
.model N1 NMOS (LEVEL=1 VTO=.75 KP=.0025 LAMBDA=.04 IS=1e-30)
.model P2 PMOS (LEVEL=1 VTO=-.87 KP=.0025 LAMBDA=.03 IS=1e-30)
.model N2 NMOS (LEVEL=1 VTO=.81 KP=.0026 LAMBDA=.04 IS=1e-30)
RF stage1 timing 47k
RB gate1 timing 115k
CA stage1 0 220p{ic}
CB out 0 430p{ic}
CF out timing 100p{ic}
.temp 27
.options TNOM=27 METHOD=gear RELTOL=1e-8 ABSTOL=1e-12 CHGTOL=1e-17
.tran .5n 18u 0 .5n{uic}
.end
"""
FIXTURE = IdealStartup(TwoStageDC(
    3.3, MOSDC(.83,.0036,.03), MOSDC(.75,.005,.04), MOSDC(.87,.004,.03), MOSDC(.81,.00481,.04),
    47000.,115000.,100e-12), 220e-12, 430e-12)


def ref(history):
    zero = history is StartHistory.ZERO_EXTERNAL_CHARGE
    t, v1, out, timing, gate1 = run_owned_spice(
        DECK.format(ic=" IC=0" if zero else "", uic=" UIC" if zero else ""),
        "v(stage1) v(out) v(timing) v(gate1)")
    if not np.isfinite([t,v1,out,timing,gate1]).all() or not np.all(np.diff(t)>0) or t[-1] < 17.999e-6:
        raise AssertionError("Incomplete reference through 18 µs.")
    np.testing.assert_allclose(timing, gate1, rtol=0, atol=5e-8)
    return t, np.array([v1,out,timing])


def measure(history, dt):
    v = initialize_ideal_start(FIXTURE, history)
    grid = np.arange(int(round(18e-6/dt))+1)*dt
    trace, steps = [v], []
    for _ in grid[1:]:
        step = step_ideal_start(FIXTURE, v, dt)
        v = step.nodes_v
        trace.append(v)
        steps.append(step)
    return grid, np.array(trace).T, steps


def crossings(t, y):
    ix = np.flatnonzero((y[:-1] < 1.65) & (y[1:] >= 1.65))
    return t[ix] + (1.65-y[ix]) * (t[ix+1]-t[ix]) / (y[ix+1]-y[ix])


class IntegratedStartupTest(unittest.TestCase):
    def test_distinct_histories_and_independent_reference(self):
        op = StartHistory.OPERATING_POINT
        cold = StartHistory.ZERO_EXTERNAL_CHARGE
        self.assertEqual(initialize_ideal_start(FIXTURE, cold), (0.,0.,0.))
        for mode in (op,cold):
            with self.subTest(history=mode):
                t, y = ref(mode)
                errors = []
                rates = (2e-9,) if mode is op else (.2e-9,.1e-9)
                for dt in rates:
                    g, v, states = measure(mode, dt)
                    wanted = np.array([np.interp(g[1:],t,a) for a in y])
                    errors.append(float(np.max(np.abs(v[:,1:]-wanted))))
                    self.assertLess(errors[-1], .025)
                    self.assertLess(max(max(map(abs,s.residuals_a)) for s in states), 5.01e-11)
                    self.assertLess(max(abs(sum(s.charge_c)) for s in states), 1e-23)
                    da, db, dtiming = v[:,-1]-v[:,0]
                    charge_b = FIXTURE.c_output_ground_f*db+FIXTURE.dc_topology.c_timing_f*(db-dtiming)
                    self.assertAlmostEqual(fsum(s.charge_c[1] for s in states), charge_b, delta=1e-22)
                    if mode is op:
                        self.assertLess(float(np.max(np.ptp(v, axis=1))), 1e-8)
                        self.assertEqual(len(crossings(t, y[1])), 0)
                        op_trace = v[:,0]
                    else:
                        expected_edges = crossings(t, y[1])
                        self.assertEqual(len(expected_edges), 2)
                        np.testing.assert_allclose(crossings(g, v[1]), expected_edges,
                                                   atol=1.5e-9, rtol=0.)
                if mode is cold:
                    self.assertLess(errors[-1], .65*errors[0])
                    # The OP trace is a wrong history for cold-start evidence,
                    # even with identical devices, values and constant supply.
                    self.assertGreater(float(np.max(np.abs(v-op_trace[:,None]))), .5)

    def test_explicit_mode_and_in_domain_drain_voltage_required(self):
        with self.assertRaises(ValueError):
            initialize_ideal_start(FIXTURE, "zero")
        for state in ((0.,4.,0.), (float("nan"),0.,0.), ("0",0.,0.)):
            with self.subTest(state=state), self.assertRaises(ValueError):
                step_ideal_start(FIXTURE,state,1e-9)

    def test_shunt_mutant_is_not_the_floating_topology(self):
        t, nominal = ref(StartHistory.ZERO_EXTERNAL_CHARGE)
        shunt = DECK.replace("CF out timing", "CF out 0").format(ic=" IC=0",uic=" UIC")
        bad_t, bad = run_owned_spice(shunt, "v(out)")
        self.assertGreater(float(np.max(np.abs(nominal[1]-np.interp(t,bad_t,bad)))), 2.)
        self.assertEqual(len(crossings(bad_t, bad)), 1)
