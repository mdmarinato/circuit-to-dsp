"""C99 numeric-probe qualification; no speech, music, audio files or playback."""

import ctypes as ct
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from circuit2dsp.spice_runtime import load_spice
from circuit2vult.native_self_sensing_sw_c99 import RATES, emit_c

SOURCE = b"""Authored self sensing switch numeric candidate
Vbus rail 0 7.7
Rcharge rail n 17000
Cs n 0 73n IC=0.7
Ssh n 0 n 0 hist OFF
.model hist sw VT=3.6 VH=1.1 RON=270 ROFF=6meg
.tran 20n 24m UIC
.end"""
# Independent native simulator source, no translation from product coefficients.
ORACLE = """Separate native reference for same nominal device and initial charge
Vs battery 0 7.7
Rp battery cap 17k
Ct cap 0 73n IC=0.7
Sp cap 0 cap 0 device OFF
.model device SW(RON=270 ROFF=6Meg VT=3.6 VH=1.1)
.options reltol=1e-8 abstol=1e-12 vntol=1e-10
.tran 3n 9m 0 3n UIC
.end
"""


class State(ct.Structure):
    _fields_ = [("time", ct.c_double), ("correction", ct.c_double), ("steady", ct.c_int)]


def continuous_reference(t, ron):
    """Independent closed-form reference, using named numerical fixture data."""
    vdd, rp, cap, roff, lower, upper, ic = 7.7, 17000, 73e-9, 6e6, 2.5, 4.7, .7
    off_g = 1 / rp + 1 / roff
    on_g = 1 / rp + 1 / ron
    hi = vdd / rp / off_g
    lo = vdd / rp / on_g
    tc, td = cap / off_g, cap / on_g
    first = tc * math.log((hi - ic) / (hi - upper))
    down = td * math.log((upper - lo) / (lower - lo))
    up = tc * math.log((hi - lower) / (hi - upper))
    period = up + down
    phase = np.remainder(t - first, period)
    startup = t < first
    closed = (~startup) & (phase < down)
    # Mask exponential branches to avoid evaluating impossible time values.
    signal = np.empty_like(t)
    signal[startup] = hi - (hi - ic) * np.exp(-t[startup] / tc)
    signal[closed] = lo + (upper - lo) * np.exp(-phase[closed] / td)
    charge = (~startup) & (~closed)
    signal[charge] = hi - (hi - lower) * np.exp(-(phase[charge] - down) / tc)
    return first, down, period, signal, closed


def library(root, raw, rate):
    name = root / f"probe{rate}"
    name.with_suffix(".c").write_text(emit_c(raw, rate))
    subprocess.run([shutil.which("cc"), "-std=c99", "-Wall", "-Wextra", "-Werror", "-pedantic",
                    "-O2", "-shared", "-fPIC", str(name.with_suffix(".c")), "-lm",
                    "-o", str(name.with_suffix(".so"))], check=True)
    # A new library path for each case prevents loader caching a replaced file.
    api = ct.CDLL(str(name.with_suffix(".so")))
    api.c2d_sw_reset.argtypes = [ct.POINTER(State)]
    api.c2d_sw_reset.restype = None
    api.c2d_sw_process.argtypes = [ct.POINTER(State), ct.POINTER(ct.c_double),
                                   ct.POINTER(ct.c_ubyte), ct.c_size_t]
    api.c2d_sw_process.restype = None
    return api


def run(api, state, chunks):
    values, states = [], []
    for n in chunks:
        volts, closed = (ct.c_double * n)(), (ct.c_ubyte * n)()
        api.c2d_sw_process(ct.byref(state), volts, closed, n)
        values.extend(volts)
        states.extend(closed)
    return np.array(values), np.array(states, dtype=np.uint8)


class ExportTest(unittest.TestCase):
    def test_cli_and_hard_rejections(self):
        with TemporaryDirectory() as temp:
            src = Path(temp) / "candidate.cir"
            src.write_bytes(SOURCE)
            cmd = [sys.executable, "-m", "circuit2vult.native_self_sensing_sw_c99",
                   str(src), "--sample-rate", "48000"]
            actual = subprocess.check_output(cmd, timeout=5)
            self.assertEqual(actual.decode(), emit_c(SOURCE, 48000))
            for raw, message in (
                (SOURCE.replace(b"73n", b"1n"), "bounded raw numerical"),
                (SOURCE.replace(b"RON=270", b"RON=1u"), "bounded raw numerical"),
                (SOURCE.replace(b"73n", b"10m"), "bounded raw numerical"),
                (SOURCE.replace(b"73n IC=0.7", b"10m IC=4.69"), "bounded raw numerical"),
                (SOURCE.replace(b".end", b"RL n 0 10k\n.end"), "exactly four components"),
                (SOURCE.replace(b"n 0 n 0 hist", b"n 0 rail 0 hist"), "switch branch"),
            ):
                with self.subTest(message=message):
                    src.write_bytes(raw)
                    result = subprocess.run(cmd, capture_output=True, timeout=5)
                    self.assertEqual(result.returncode, 2, result.stderr)
                    self.assertEqual(result.stdout, b"")
                    self.assertIn(message.encode(), result.stderr)
        rate_limited = SOURCE.replace(b"73n", b"13n")
        with self.assertRaisesRegex(ValueError, "bounded raw numerical"):
            emit_c(rate_limited, 48000)
        self.assertIn("Fixed sample rate: 96000", emit_c(rate_limited, 96000))
        for unsupported in (True, 48000.0, 32000, 192000):
            with self.subTest(rate=unsupported), self.assertRaises(ValueError):
                emit_c(SOURCE, unsupported)

    @unittest.skipUnless(shutil.which("cc"), "C99 compiler unavailable")
    def test_compiled_startup_frequency_extrema_and_phase_against_external_solver(self):
        spice = load_spice()
        spice.ngSpice_Init(*([None] * 7))

        def cmd(text):
            self.assertEqual(spice.ngSpice_Command(text.encode()), 0, text)

        for ron in (270, 4400):
            with TemporaryDirectory() as temp:
                root = Path(temp)
                fixture, table = root / "oracle.cir", root / "oracle.dat"
                native = SOURCE if ron == 270 else SOURCE.replace(b"RON=270", b"RON=4400")
                fixture.write_text(ORACLE if ron == 270 else ORACLE.replace("RON=270", "RON=4.4k"))
                try:
                    cmd(f"source {fixture}")
                    cmd("run")
                    cmd("set wr_singlescale")
                    cmd(f"wrdata {table} v(cap)")
                    t, ref_v = np.loadtxt(table).T
                finally:
                    cmd("unset wr_singlescale")
                    cmd("destroy all")
                    cmd("remcirc")
                slopes = np.diff(ref_v)
                maxima = np.flatnonzero((slopes[:-1] > 0) & (slopes[1:] < 0)) + 1
                minima = np.flatnonzero((slopes[:-1] < 0) & (slopes[1:] > 0)) + 1
                for rate in RATES:
                    with self.subTest(ron=ron, sample_rate=rate):
                        api = library(root, native, rate)
                        full, split = State(), State()
                        api.c2d_sw_reset(ct.byref(full))
                        api.c2d_sw_reset(ct.byref(split))
                        n = int(.0085 * rate)
                        time = np.arange(n) / rate
                        values, closed = run(api, full, (n,))
                        chunk_sizes = (1, 0, 64, 17, 203, n - 285)
                        other, other_closed = run(api, split, chunk_sizes)
                        self.assertEqual(values.tobytes(), other.tobytes())
                        self.assertEqual(closed.tobytes(), other_closed.tobytes())
                        self.assertEqual((full.time, full.correction, full.steady), (split.time, split.correction, split.steady))
                        api.c2d_sw_reset(ct.byref(full))
                        self.assertEqual(run(api, full, (n,))[0].tobytes(), values.tobytes())
                        first, down, period, analytic_v, analytic_closed = continuous_reference(time, ron)
                        np.testing.assert_array_equal(closed, analytic_closed.astype(np.uint8))
                        self.assertLess(float(np.max(np.abs(values - analytic_v))), 2e-9)

                        # ngspice captures continuous extrema, which a raw grid
                        # may miss. Compare sampled extrema on the same grid.
                        self.assertGreaterEqual(len(maxima), 6)
                        self.assertGreaterEqual(len(minima), 6)
                        self.assertLess(abs(t[maxima[0]] - first), 1e-7)
                        self.assertLess(abs(t[minima[0]] - first - down), 1e-7)
                        self.assertLess(np.max(np.abs(np.diff(t[maxima]) - period)), 2e-7)
                        self.assertLess(np.max(np.abs(ref_v[maxima] - 4.7)), .005)
                        self.assertLess(np.max(np.abs(ref_v[minima] - 2.5)), .005)
                        interp = np.interp(time, np.insert(t, 0, 0.), np.insert(ref_v, 0, .7))
                        self.assertLess(float(np.max(np.abs(values - interp))), .04)
                        self.assertLess(abs(float(np.max(values) - np.max(interp))), .01)
                        self.assertLess(abs(float(np.min(values[time > first]) -
                                                  np.min(interp[time > first]))), .01)
                        if os.getenv("C2D_SW_NUMERIC_EVIDENCE") == "1":
                            print(f"ron={ron} rate={rate} first={first:.12g}s "
                                  f"frequency={1 / period:.9g}Hz "
                                  f"ng_first_err={abs(t[maxima[0]] - first):.5g}s "
                                  f"ng_period_maxerr={np.max(np.abs(np.diff(t[maxima]) - period)):.5g}s "
                                  f"ng_extrema_maxerr={max(np.max(np.abs(ref_v[maxima] - 4.7)), np.max(np.abs(ref_v[minima] - 2.5))):.5g}V "
                                  f"ng_sample_maxerr={np.max(np.abs(values - interp)):.5g}V "
                                  f"analytic_sample_maxerr={np.max(np.abs(values - analytic_v)):.5g}V")
                        if ron == 4400:
                            # For the wide-dwell case every reported transition
                            # must bracket the matching continuous switch time.
                            rises = np.flatnonzero(np.diff(closed.astype(int)) == 1) + 1
                            falls = np.flatnonzero(np.diff(closed.astype(int)) == -1) + 1
                            def bracket(indices, events):
                                delta = time[indices] - t[events[:len(indices)]]
                                self.assertGreater(len(delta), 5)
                                self.assertTrue(np.all(delta >= -1e-7))
                                self.assertTrue(np.all(delta <= 1 / rate + 1e-7))
                            bracket(rises, maxima)
                            bracket(falls, minima)
