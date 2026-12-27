"""Compile and qualify causal numerical voltage streaming against the offline probe."""

import ctypes as ct
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from circuit2vult.native_self_sensing_sw_band import probe
from circuit2vult.native_self_sensing_sw_stream import emit_stream_c
from scripts.check_self_sensing_sw_band import AUTHORED, RATES


class State(ct.Structure):
    _fields_ = [("history", ct.c_double * 1026), ("elapsed", ct.c_double), ("correction", ct.c_double),
                ("head", ct.c_uint), ("phase", ct.c_uint), ("started", ct.c_uint)]


def compile_library(tmp, raw, rate):
    source = tmp / "stream.c"
    source.write_text(emit_stream_c(raw, rate))
    lib = tmp / "stream.so"
    subprocess.run(["cc", "-std=c99", "-O2", "-pedantic", "-Wall", "-Wextra", "-Werror", "-shared",
                    "-fPIC", str(source), "-lm", "-o", str(lib)], check=True)
    api = ct.CDLL(str(lib))
    api.c2d_sw_stream_reset.argtypes = [ct.POINTER(State)]
    api.c2d_sw_stream_reset.restype = None
    api.c2d_sw_stream_process.argtypes = [ct.POINTER(State), ct.POINTER(ct.c_double), ct.c_size_t]
    api.c2d_sw_stream_process.restype = None
    api.c2d_sw_stream_state_bytes.restype = ct.c_size_t
    return api, lib


def run(api, state, chunks):
    result = []
    for size in chunks:
        values = (ct.c_double * size)()
        api.c2d_sw_stream_process(ct.byref(state), values, size)
        result.extend(values)
    return np.asarray(result)


class StreamTest(unittest.TestCase):
    @unittest.skipUnless(shutil.which("cc"), "C99 compiler unavailable")
    def test_causal_contract_reset_split_and_delay_falsifier(self):
        for rate in RATES:
            for source in (AUTHORED, AUTHORED.replace(b"RON=270", b"RON=4400")):
                with self.subTest(rate=rate, branch=source), TemporaryDirectory() as dir:
                    api, lib = compile_library(Path(dir), source, rate)
                    self.assertEqual(api.c2d_sw_stream_state_bytes(), ct.sizeof(State))
                    state = State()
                    api.c2d_sw_stream_reset(ct.byref(state))
                    y = run(api, state, (4096,))
                    api.c2d_sw_stream_reset(ct.byref(state))
                    z = run(api, state, (1, 0, 64, 333, 2048, 1650))
                    self.assertEqual(y.tobytes(), z.tobytes())
                    api.c2d_sw_stream_reset(ct.byref(state))
                    self.assertEqual(run(api, state, (4096,)).tobytes(), y.tobytes())
                    oracle = probe(source, rate, 4096)
                    self.assertLess(np.max(np.abs(y - oracle)), 2e-8)
                    # An implementation shifted by exactly one output frame
                    # must not pass the full waveform comparison at any rate.
                    self.assertGreater(np.max(np.abs(y[:-1] - oracle[1:])), .01)
                    if shutil.which("nm"):
                        imports = subprocess.check_output(["nm", "-u", str(lib)], text=True)
                        self.assertNotRegex(imports, r"\b(malloc|calloc|realloc|free)\b")

    def test_cli_and_limits(self):
        with TemporaryDirectory() as dir:
            src = Path(dir) / "case.cir"
            src.write_bytes(AUTHORED)
            cmd = [sys.executable, "-m", "circuit2vult.native_self_sensing_sw_stream",
                   str(src), "--sample-rate", "48000"]
            data = subprocess.check_output(cmd, timeout=10)
            self.assertEqual(data.decode(), emit_stream_c(AUTHORED, 48000))
            src.write_bytes(AUTHORED.replace(b".end", b"RL n 0 1k\n.end"))
            result = subprocess.run(cmd, timeout=10, capture_output=True)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, b"")
        for invalid in (True, 48000., 22050, 192000):
            with self.assertRaises(ValueError):
                emit_stream_c(AUTHORED, invalid)
        with self.assertRaisesRegex(ValueError, "bounded"):
            emit_stream_c(AUTHORED.replace(b"73n", b"1n"), 48000)
