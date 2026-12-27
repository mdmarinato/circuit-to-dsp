"""Compare ideal prime terminals to native and explicitly split ngspice decks."""
from dataclasses import replace
from math import fsum
import unittest

import numpy as np

from circuit2vult.cmos_dc import MOSDC
from circuit2vult.mos_prime import PrimeFixture, prime_dc, step_prime
from test_mos_level1_bounds import run_owned_spice

SPLIT = """Owned asymmetric split-terminal MOS1 and explicit overlap capacitor
VDD rail 0 3.6
VG gate 0 PWL(0 1.12 1u 1.12 2.5u 2.02 6u 2.02 7.5u 1.12 10u 1.12)
RL rail d 220
RRET s 0 120
RD d dp 650
RS sp s 270
M1 dp gate sp 0 N1 W=80u L=40u
CGD dp gate 180p
.model N1 NMOS (LEVEL=1 VTO=.75 KP=.0025 GAMMA=0 LAMBDA=.04 IS=1e-30)
.temp 27
.options TNOM=27 METHOD=gear RELTOL=1e-8 ABSTOL=1e-12 CHGTOL=1e-17
.tran .25n 10u 0 .25n
.end
"""
NATIVE = (SPLIT.replace("RD d dp 650\nRS sp s 270\n","")
          .replace("M1 dp gate sp 0","M1 d gate s 0")
          .replace("CGD dp gate 180p\n","")
          .replace("IS=1e-30)", "IS=1e-30 RD=650 RS=270 CGDO=2.25u)"))
MODEL=PrimeFixture(3.6,MOSDC(.75,.005,.04),650.,270.,220.,120.,180e-12)


def ref(deck=SPLIT,native=False):
    generic = "v(d) v(s) i(VDD) i(VG)"
    if native:
        saved = deck.replace(".tran", ".save all @m1[vgs] @m1[vds]\n.tran")
        t, gate, gs, ds, *outer = run_owned_spice(saved,"v(gate) @m1[vgs] @m1[vds] "+generic)
        sp = gate-gs
        trace = np.asarray([t,sp+ds,sp,*outer])
    else:
        trace = run_owned_spice(deck,"v(dp) v(sp) "+generic)
    if (not np.isfinite(trace).all() or not np.all(np.diff(trace[0])>0)
            or trace[0,-1] < 9.9999e-6):
        raise AssertionError("Incomplete independent trace through 10 µs.")
    return trace


def measure(fixture,step_s):
    times = np.arange(round(10e-6/step_s)+1)*step_s
    gates = np.interp(times,[0.,1e-6,2.5e-6,6e-6,7.5e-6,10e-6],
                      [1.12,1.12,2.02,2.02,1.12,1.12])
    step = prime_dc(fixture,float(gates[0]))
    rows, history = [], []
    def save(s):
        rows.append((s.state.drain_prime_v,s.source_prime_v,s.drain_v,s.source_v,
                     -s.drain_current_a,-s.gate_current_a))
        history.append(s)
    save(step)
    for gate in gates[1:]:
        step = step_prime(fixture,step.state,float(gate),step_s)
        save(step)
    return times,np.array(rows).T,history


class MOSPrimeTest(unittest.TestCase):
    def assert_native_alias(self, internal, external):
        self.assertEqual(internal.shape, external.shape)
        self.assertTrue(internal.size and np.isfinite(internal).all() and np.isfinite(external).all())
        magnitude = np.maximum(abs(internal), abs(external))
        self.assertTrue(np.all(magnitude <= MODEL.vdd_v))
        # Independently evaluated native probes can differ by one bit at
        # full wrdata precision. Two binary64 ULPs of the larger magnitude
        # allow roundoff in both paths, with a 4.44e-16 V absolute floor
        # when cancellation leaves a difference near zero.
        allowed_v = 2 * np.spacing(np.maximum(1., magnitude))
        error_v = abs(internal-external)
        self.assertTrue(np.all(error_v <= allowed_v),
                        f"Native zero-R differential probes differ by up to {error_v.max():.3g} V.")

    def test_native_alias_gate_is_roundoff_only(self):
        self.assert_native_alias(np.array([0., 3.5]), np.array([np.spacing(1.), np.nextafter(3.5, 4.)]))
        for base, changed in ((0., 1e-14), (3.5, 3.5+1e-12), (3.7, 3.7), (np.nan, np.nan)):
            with self.subTest(base=base, changed=changed), self.assertRaises(AssertionError):
                self.assert_native_alias(np.array([base]), np.array([changed]))

    def test_both_node_pairs_currents_charge_and_two_steps(self):
        t,*data=ref()
        t_native,*native=ref(NATIVE,True)
        for idx,trace in enumerate(native):
            np.testing.assert_allclose(np.interp(t_native,t,data[idx]),trace,
                                       atol=1e-5 if idx<4 else 1e-8,rtol=0.)
        errors=[]
        for dt in (2e-9,1e-9):
            with self.subTest(step=dt):
                grid,vals,history=measure(MODEL,dt)
                wanted=np.array([np.interp(grid,t,y) for y in data])
                errors.append(float(np.max(abs(vals[:4]-wanted[:4]))))
                self.assertLess(errors[-1],.002)
                self.assertLess(float(np.max(abs(vals[4:]-wanted[4:]))),4e-6)
                source_from_load = wanted[3]/MODEL.external_source_ohm
                self.assertLess(float(np.max(abs(np.array([s.source_current_a for s in history])
                                                 - source_from_load))),4e-6)
                self.assertLess(max(max(map(abs,s.residuals_a)) for s in history),2.1e-13)
                self.assertTrue(all(sum(s.transfer_c)==0. for s in history))
                # Charge from independent source-current integral; select a
                # ramp end with substantial nonzero net device charge.
                target=float(np.interp(2.5e-6,t,np.r_[0.,np.cumsum(np.diff(t)*.5*(data[-1][1:]+data[-1][:-1]))]))
                got=fsum(s.transfer_c[0] for at,s in zip(grid,history) if at<=2.5e-6+dt*.1)
                self.assertAlmostEqual(target,got,delta=6e-14)
        self.assertLess(errors[1],.60*errors[0])

    def test_wrong_series_and_wrong_capacitive_terminal_fail(self):
        t,*data=ref()
        for label,deck in (("swapped",SPLIT.replace("RD d dp 650","RD d dp 270").replace("RS sp s 270","RS sp s 650")),
                           ("wrong node",SPLIT.replace("CGD dp gate","CGD d gate"))):
            with self.subTest(label=label):
                tm,*mutant=ref(deck)
                peak=np.max(np.abs(np.array([np.interp(t,tm,y) for y in mutant[:4]])-np.array(data[:4])))
                self.assertGreater(float(peak),.02)

    def test_zero_resistance_collapses_each_terminal_and_rejects_invalid_inputs(self):
        for fixture in (replace(MODEL,rd_ohm=0.),replace(MODEL,rs_ohm=0.),replace(MODEL,rd_ohm=0.,rs_ohm=0.)):
            start=prime_dc(fixture,1.12)
            step=step_prime(fixture,start.state,1.121,1e-9)
            if fixture.rd_ohm == 0.:
                self.assertEqual(step.drain_v,step.state.drain_prime_v)
            if fixture.rs_ohm == 0.:
                self.assertEqual(step.source_v,step.source_prime_v)
        native_zero = NATIVE.replace("RD=650 RS=270", "RD=0 RS=0").replace(
            ".tran", ".save all @m1[vgs] @m1[vds]\n.tran")
        _,gs,ds,ext_gs,ext_ds = run_owned_spice(native_zero,"@m1[vgs] @m1[vds] v(gate,s) v(d,s)")
        # Native directly saved differential probes still have independent
        # numerical evaluation paths; the typed solver aliases above are exact.
        self.assert_native_alias(gs,ext_gs)
        self.assert_native_alias(ds,ext_ds)
        with self.assertRaises(ValueError):
            prime_dc(replace(MODEL,rd_ohm=-1.),1.12)
        with self.assertRaises(ValueError):
            step_prime(MODEL,prime_dc(MODEL,1.12).state,6.,1e-9)
