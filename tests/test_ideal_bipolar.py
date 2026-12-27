"""Discriminate a strict ideal-only profile with independent numerical tests."""

import ctypes
import hashlib
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from circuit2dsp.spice_runtime import load_spice
from circuit2vult.ideal_bipolar import emit_ideal_bipolar_c, read_ideal_bipolar

# Independently authored strict profile; neither Falstad syntax nor its saved state.
SOURCE = b"""c2d.ideal_bipolar_rc.v1
port output OUT 0 unloaded
amp ideal_comparator POS TIMING OUT 0 12.5
r_timing OUT TIMING 16000
c_timing TIMING 0 220e-9
r_feedback OUT POS 100000
r_ground POS 0 100000
"""
PERIOD = 2 * 16000 * 220e-9 * math.log(3)
# Independent literal switch network for the same ideal circuit, not derived
# from the text parser, model, or its C coefficients.
ORACLE = """Ideal comparator rail switching and RC charge
Vp hi 0 12.5
Vn lo 0 -12.5
Splus hi out 0 timing sw ON
Sminus lo out timing 0 sw OFF
.model sw SW(RON=1u ROFF=1e12 VT=0 VH=6.25)
Rt out timing 16000
Rf out plus 100k
Rg plus 0 100k
Ct timing 0 220n IC=-3
.tran 0.5u 70m 0 0.5u UIC
.end
"""


class State(ctypes.Structure):
    _fields_ = [("phase", ctypes.c_double)]


class IdealBipolarTest(unittest.TestCase):
    def test_dedicated_lab_command_exports_only_declared_text(self):
        with TemporaryDirectory() as tmp:
            fixture = Path(tmp) / "ideal.txt"
            fixture.write_bytes(SOURCE)
            args = [sys.executable, "-m", "circuit2vult.ideal_bipolar", str(fixture)]
            receipt = json.loads(subprocess.check_output(args, timeout=5))
            self.assertEqual(receipt["source_sha256"], hashlib.sha256(SOURCE).hexdigest())
            c_code = subprocess.check_output(args + ["--emit-c", "--sample-rate", "96000"], text=True, timeout=5)
            self.assertEqual(c_code, emit_ideal_bipolar_c(SOURCE, sample_rate=96000))
            fixture.write_bytes(SOURCE + b"r_load OUT 0 1000\n")
            refused = subprocess.run(args + ["--emit-c"], capture_output=True, timeout=5)
            self.assertEqual(refused.returncode, 2)
            self.assertEqual(refused.stdout, b"")
            self.assertIn(b"Expected the exact explicit ideal bipolar profile", refused.stderr)

    def test_ideal_threshold_period_and_source(self):
        result = read_ideal_bipolar(SOURCE)
        self.assertEqual(result.source_sha256, hashlib.sha256(SOURCE).hexdigest())
        self.assertEqual(result.rail_v, 12.5)
        self.assertEqual(result.trip_v, 6.25)
        self.assertAlmostEqual(result.frequency_hz, 1 / PERIOD, places=12)
        slow = SOURCE.replace(b"16000", b"32000")
        self.assertAlmostEqual(read_ideal_bipolar(slow).frequency_hz, .5 / PERIOD, places=12)
        self.assertNotEqual(emit_ideal_bipolar_c(SOURCE), emit_ideal_bipolar_c(slow))

    def test_refuses_wrong_pins_loading_model_and_non_native_formats(self):
        for bad in (
            SOURCE.replace(b"POS TIMING OUT", b"TIMING POS OUT"),
            SOURCE.replace(b"OUT 0 unloaded", b"OUT 0 loaded"),
            SOURCE.replace(b"OUT 0 unloaded", b"TIMING 0 unloaded"),
            SOURCE.replace(b"ideal_comparator", b"LM741"),
            SOURCE.replace(b"0 12.5", b"1 12.5"),
            SOURCE + b"r_load OUT 0 1000\n",
            SOURCE.replace(b"c_timing TIMING 0", b"r_timing OUT TIMING"),
            SOURCE.replace(b"TIMING 0 220", b"POS 0 220"),
            SOURCE.replace(b"220e-9", b"NaN"),
            SOURCE.replace(b"16000", b"1e99"),
            SOURCE.replace(b"c2d.ideal_bipolar_rc.v1", b"$ 1 0.000015625 0.8 61 10 50"),
            SOURCE.replace(b"port", b"po\x0brt"),
        ):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                emit_ideal_bipolar_c(bad)
        for rate in (8000, 48000.0, True):
            with self.assertRaises(ValueError):
                emit_ideal_bipolar_c(SOURCE, sample_rate=rate)

    def test_independent_ngspice_switch_reference(self):
        spice = load_spice()
        spice.ngSpice_Init(*([None] * 7))

        def cmd(text):
            self.assertEqual(spice.ngSpice_Command(text.encode()), 0, text)

        with TemporaryDirectory() as directory:
            root = Path(directory)
            for resistance, deck, profile in (
                    (16000, ORACLE, SOURCE),
                    (32000, ORACLE.replace("16000", "32000"), SOURCE.replace(b"16000", b"32000"))):
                src = root / f"{resistance}.cir"
                dst = root / f"{resistance}.dat"
                src.write_text(deck)
                try:
                    cmd(f"source {src}")
                    cmd("run")
                    cmd("set wr_singlescale")
                    cmd(f"wrdata {dst} v(out) v(timing)")
                    t, out, cap = np.loadtxt(dst).T
                    rises = t[np.flatnonzero((out[:-1] < 0) & (out[1:] > 0)) + 1]
                    falls = t[np.flatnonzero((out[:-1] > 0) & (out[1:] < 0)) + 1]
                    rises = rises[rises > .015]
                    periods = np.diff(rises)
                    self.assertGreaterEqual(len(periods), 2)
                    model = read_ideal_bipolar(profile)
                    self.assertLess(abs(1 / np.median(periods) / model.frequency_hz - 1), 2e-4)
                    duty = [(falls[(falls > a) & (falls < b)][0] - a) / (b - a)
                            for a, b in zip(rises[:-1], rises[1:])]
                    self.assertLess(abs(np.median(duty) - .5), 2e-4)
                    self.assertAlmostEqual(np.max(out), 12.5, places=6)
                    self.assertAlmostEqual(np.min(out), -12.5, places=6)
                    self.assertAlmostEqual(np.max(cap), 6.25, places=2)
                    self.assertAlmostEqual(np.min(cap), -6.25, places=2)
                finally:
                    cmd("unset wr_singlescale")
                    cmd("destroy all")
                    cmd("remcirc")

    @unittest.skipUnless(shutil.which("cc"), "Requires a local C compiler")
    def test_compiled_one_output_has_bounded_state_period_rails_and_reset(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            for fs in (44100, 48000, 96000):
                for label, deck, period in (
                        ("nominal", SOURCE, PERIOD),
                        ("slow", SOURCE.replace(b"16000", b"32000"), PERIOD * 2)):
                    with self.subTest(rate=fs, profile=label):
                        path = root / f"{fs}-{label}"
                        path.with_suffix(".c").write_text(emit_ideal_bipolar_c(deck, sample_rate=fs))
                        subprocess.run(["cc", "-std=c99", "-Wall", "-Wextra", "-Werror",
                                        "-shared", "-fPIC", "-O2", str(path.with_suffix(".c")),
                                        "-o", str(path.with_suffix(".so"))], check=True, timeout=10)
                        api = ctypes.CDLL(str(path.with_suffix(".so")))
                        step = api.c2d_ideal_bipolar_next
                        step.argtypes = [ctypes.POINTER(State)]
                        step.restype = ctypes.c_double
                        reset = api.c2d_ideal_bipolar_reset
                        reset.argtypes = [ctypes.POINTER(State)]
                        reset.restype = None
                        state = State(.73)
                        reset(ctypes.byref(state))
                        self.assertEqual(state.phase, 0.)
                        trace = []
                        for _ in range(fs):
                            trace.append(step(ctypes.byref(state)))
                            self.assertTrue(0 <= state.phase < 1)
                        edges = [i for i in range(1, fs) if trace[i] > trace[i - 1]]
                        self.assertEqual(set(trace), {-12.5, 12.5})
                        self.assertLess(abs(trace.count(12.5) / fs - .5), .015)
                        self.assertLess(abs((edges[-1] - edges[0]) - (len(edges) - 1) * period * fs), 1.00001)
                        independent = State()
                        self.assertEqual([step(ctypes.byref(independent)) for _ in range(50)], trace[:50])
                        reset(ctypes.byref(state))
                        self.assertEqual([step(ctypes.byref(state)) for _ in range(50)], trace[:50])
