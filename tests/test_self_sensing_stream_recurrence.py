"""The optional recurrence must keep timing, refusals and offline voltage fidelity."""

import ctypes as ct
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from circuit2vult.native_self_sensing_sw_band import probe
from circuit2vult.native_self_sensing_sw_stream import emit_stream_c, emit_stream_recurrence_c
from scripts.check_self_sensing_sw_band import AUTHORED, RATES
from test_native_self_sensing_sw_stream import State, compile_library, run


class VariantState(ct.Structure):
    _fields_ = State._fields_ + [("interior_offset_v", ct.c_double), ("interiors", ct.c_uint)]


def variant_library(root, raw, rate):
    source, lib = root / "variant.c", root / "variant.so"
    source.write_text(emit_stream_recurrence_c(raw, rate))
    subprocess.run(["cc", "-std=c99", "-O2", "-Wall", "-Wextra", "-Werror", "-pedantic", "-shared",
                    "-fPIC", str(source), "-lm", "-o", str(lib)], check=True)
    api = ct.CDLL(str(lib))
    api.c2d_sw_stream_reset.argtypes = [ct.POINTER(VariantState)]
    api.c2d_sw_stream_reset.restype = None
    api.c2d_sw_stream_process.argtypes = [ct.POINTER(VariantState), ct.POINTER(ct.c_double), ct.c_size_t]
    api.c2d_sw_stream_process.restype = None
    api.c2d_sw_stream_state_bytes.restype = ct.c_size_t
    return api, lib


class RecurrenceTest(unittest.TestCase):
    @unittest.skipUnless(shutil.which("cc"), "C99 compiler unavailable")
    def test_variant_deltas_state_and_reset_for_distinct_transition_patterns(self):
        cases = (AUTHORED, AUTHORED.replace(b"RON=270", b"RON=4400"),
                 AUTHORED.replace(b"RON=270", b"RON=2"),
                 AUTHORED.replace(b"73n", b"1u"))
        for rate in RATES:
            for raw in cases:
                with self.subTest(rate=rate, raw=raw), TemporaryDirectory() as path:
                    p = Path(path)
                    variant, lib = variant_library(p, raw, rate)
                    original, _ = compile_library(p, raw, rate)
                    sa, sb = State(), VariantState()
                    original.c2d_sw_stream_reset(sa)
                    variant.c2d_sw_stream_reset(sb)
                    self.assertEqual(variant.c2d_sw_stream_state_bytes(), ct.sizeof(sb))
                    chunks = (1, 0, 31, 64, 1025, 7071)
                    reference = run(original, sa, chunks)
                    y = run(variant, sb, chunks)
                    self.assertEqual((sa.head, sa.phase, sa.elapsed, sa.correction),
                                     (sb.head, sb.phase, sb.elapsed, sb.correction))
                    self.assertLessEqual(sb.interiors, 256)
                    self.assertLessEqual(float(np.max(np.abs(y - reference))), 2e-9)
                    off = probe(raw, rate, len(y))
                    self.assertLessEqual(float(np.max(np.abs(y - off))), 2e-8)
                    self.assertGreater(float(np.max(np.abs(y[1:] - off[:-1]))), .004)
                    variant.c2d_sw_stream_reset(sb)
                    self.assertEqual(run(variant, sb, (len(y),)).tobytes(), y.tobytes())
                    if shutil.which("nm"):
                        imports = subprocess.check_output(["nm", "-u", str(lib)], text=True)
                        self.assertNotRegex(imports, r"\b(malloc|calloc|realloc|free)\b")

    def test_retains_shared_refusal_gates(self):
        for raw, rate in (
                (AUTHORED, 32000), (AUTHORED, True), (AUTHORED.replace(b"73n", b"1n"), 48000),
                (AUTHORED.replace(b".end", b"Rload n 0 1k\n.end"), 48000),
                (AUTHORED.replace(b"n 0 n 0 h", b"n 0 rail 0 h"), 44100)):
            with self.subTest(rate=rate, raw=raw):
                for emit in (emit_stream_c, emit_stream_recurrence_c):
                    with self.assertRaises(ValueError):
                        emit(raw, rate)
