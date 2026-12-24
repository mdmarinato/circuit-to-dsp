"""Use an independent KCL/charge integrator as oracle for a typed CMOS model."""
from dataclasses import replace
import unittest

import numpy as np

from circuit2vult.ideal_cmos_inverter import Initialization, LoadedCMOS, emit_loaded_cmos
from test_mos_level1_bounds import run_owned_spice


def gate_voltage(t):
    return np.interp(t, [0., 1.e-6, 2.e-6, 10.e-6, 11.e-6, 20.e-6],
                     [3., 3., 0., 0., 3., 3.])


def channel_current(overdrive, drain):
    if overdrive <= 0:
        return 0.
    v = min(drain, overdrive)
    return .008 * (overdrive * v - .5 * v*v)


def raw_node(g, y, series):
    """Solve the static core node exactly enough using monotone KCL."""
    a, b = 0., 3.
    for _ in range(35):
        node = (a + b) / 2
        up = channel_current(3. - g - .7, 3. - node)
        down = channel_current(g - .7, node)
        if up - down - (node - y) / series > 0:
            a = node
        else:
            b = node
    return (a+b) / 2


def independent_dc(g, series=1000., load=2000.):
    # In DC, both explicit resistors carry the same current from core to mid.
    core = raw_node(g, 1.5, series+load)
    return 1.5 + (core-1.5)*load/(load+series)


def integrate(operating_point):
    # Frozen oracle: values and driven nodes restated independently; this
    # function never consumes emitter output, simulator data, or fixture objects.
    h = 1e-9
    y = independent_dc(3.) if operating_point else 0.
    samples = []
    for i in range(20000):
        t = i*h

        def f(at, v):
            return ((raw_node(gate_voltage(at), v, 1000.) - v) / 1000
                    - (v-1.5)/2000) / 2e-9

        a = f(t, y)
        b = f(t+h/2, y+h*a/2)
        c = f(t+h/2, y+h*b/2)
        d = f(t+h, y+h*c)
        y += h*(a+2*b+2*c+d)/6
        if i % 20 == 19:
            samples.append(y)
    grid = np.arange(1,1001)*20e-9
    return grid, np.array(samples)


def measure(fixture):
    t, out, core, gate = run_owned_spice(emit_loaded_cmos(fixture), "v(out) v(core) v(gate)")
    if (not np.all(np.diff(t) > 0) or t[0] > 20e-9 or t[-1] < 19.9999e-6
            or not np.isfinite([t, out, core, gate]).all()):
        raise AssertionError("Incomplete numerical trace.")
    np.testing.assert_allclose(gate, gate_voltage(t), atol=2e-7, rtol=0)
    return t, out, core


class LoadedCMOSTest(unittest.TestCase):
    def test_declared_initial_state_and_injection_never_pass(self):
        for mutant in (replace(LoadedCMOS(), vdd=float("nan")),
                       replace(LoadedCMOS(), output_cap_f=0),
                       replace(LoadedCMOS(), output_series_ohm=True),
                       replace(LoadedCMOS(), initialization="UIC\n.include evil")):
            with self.subTest(mutant=mutant), self.assertRaises(ValueError):
                emit_loaded_cmos(mutant)

    def test_switching_charge_resistance_both_halves_and_init(self):
        base = LoadedCMOS(initialization=Initialization.OPERATING_POINT)
        zero_start = replace(base, initialization=Initialization.ZERO_EXTERNAL_CHARGE)
        for fixture in (base, zero_start):
            with self.subTest(initialization=fixture.initialization):
                op = fixture.initialization is Initialization.OPERATING_POINT
                grid, target = integrate(op)
                t, out, core = measure(fixture)
                observed = np.interp(grid, t, out)
                np.testing.assert_allclose(observed, target, atol=2e-5, rtol=0)
                # Check KCL at actual simulator times; don't linearly interpolate
                # the fast algebraic core transition onto the capacitor grid.
                selected = np.arange(0, len(t), 7)
                g = gate_voltage(t[selected])
                core_target = [raw_node(vg, y, 1000.) for vg, y in zip(g, out[selected])]
                np.testing.assert_allclose(core[selected], core_target, atol=3e-5, rtol=0)
                for window in ((1e-6, 9e-6), (10e-6, 19e-6)):
                    idx = (grid > window[0]) & (grid < window[1])
                    y, ref, time = observed[idx], target[idx], grid[idx]
                    if y[-1] < y[0]:
                        y, ref, time = y[::-1], ref[::-1], time[::-1]
                    self.assertAlmostEqual(np.interp(1.5, y, time), np.interp(1.5, ref, time), delta=2e-9)
                self.assertAlmostEqual(np.interp(9.9e-6, t, out), independent_dc(0.), delta=.008)
                self.assertAlmostEqual(out[-1], independent_dc(3.), delta=.008)
                if op:
                    self.assertAlmostEqual(out[0], independent_dc(3.), delta=1e-6)
                else:
                    self.assertLess(out[0], .05)
                for bad in (replace(fixture, output_cap_f=4e-9),
                            replace(fixture, output_series_ohm=500.)):
                    tb, wrong, _ = measure(bad)
                    self.assertGreater(float(np.max(np.abs(np.interp(grid, tb, wrong)-target))), .1)

    def test_loaded_output_impedance_pull_up_and_down(self):
        base = LoadedCMOS(initialization=Initialization.OPERATING_POINT)
        loads = (1800., 2200.)
        measured = [measure(replace(base, load_ohm=load)) for load in loads]
        for gate, when in ((0., 9.99e-6), (3., 20.e-6)):
            with self.subTest(gate=gate):
                voltages = [np.interp(when, t, out) for t, out, _ in measured]
                currents = [(np.interp(when, t, core) - v)/1000
                            for v, (t, _, core) in zip(voltages, measured)]
                exact = [independent_dc(gate, load=load) for load in loads]
                ideal_i = [(v - 1.5)/r for v, r in zip(exact, loads)]
                expected = -(exact[1]-exact[0])/(ideal_i[1]-ideal_i[0])
                actual = -(voltages[1]-voltages[0])/(currents[1]-currents[0])
                self.assertAlmostEqual(actual, expected, delta=.07)
