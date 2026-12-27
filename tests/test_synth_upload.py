"""Qualify the bounded netlist → paired WAV and C upload without running a deck."""

import base64
import ctypes as c
import hashlib
from http.client import HTTPConnection
from http.server import HTTPServer
from io import BytesIO
import json
import math
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
from threading import Thread
import unittest
from unittest.mock import patch
import wave

import numpy as np

from app import ConverterHandler
from circuit2vult.synth_upload import synth_artifacts

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL = (ROOT / "fixtures/factory/schmitt-oscillator.cir").read_bytes()


class HttpSynthUpload(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server = HTTPServer(("127.0.0.1", 0), ConverterHandler)
        cls.addClassCleanup(server.server_close)
        cls.address = server.server_address
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        cls.addClassCleanup(worker.join)
        cls.addClassCleanup(server.shutdown)

    def post(self, circuit, path="/circuit-graph"):
        conn = HTTPConnection(*self.address, timeout=10)
        try:
            conn.request("POST", path, circuit, {"Content-Type": "text/plain"})
            response = conn.getresponse()
            body = response.read()
            self.assertEqual(response.getheader("Cache-Control"), "no-store")
            return response.status, body
        finally:
            conn.close()

    def test_native_upload_is_hash_bound_and_tracks_component_values(self):
        presentations = []
        for path, data in (("/circuit-graph", ORIGINAL),
                           ("/circuit2vult/circuit-graph", ORIGINAL.replace(b"100n", b"150n"))):
            with patch("app.subprocess.run", side_effect=AssertionError("No uploaded deck execution")):
                status, result = self.post(data, path)
            self.assertEqual(status, 200, result)
            payload = json.loads(result)
            self.assertEqual(payload["kind"], "generated_schmitt")
            self.assertEqual(payload["source_sha256"], hashlib.sha256(data).hexdigest())
            c_source = payload["c_source"].encode("ascii")
            audio = base64.b64decode(payload["wav"])
            self.assertEqual(payload["wav_sha256"], hashlib.sha256(audio).hexdigest())
            self.assertEqual(payload["c_sha256"], hashlib.sha256(c_source).hexdigest())
            with wave.open(BytesIO(audio), "rb") as reader:
                self.assertEqual((reader.getnchannels(), reader.getsampwidth(), reader.getframerate(),
                                  reader.getnframes()), (1, 2, 48000, 96000))
                pcm = np.frombuffer(reader.readframes(reader.getnframes()), dtype="<i2")
                self.assertGreater(np.max(np.abs(pcm)), 16000)
                self.assertLess(np.max(np.abs(pcm)), 21000)
            presentations.append(payload)
        original, changed = presentations
        self.assertAlmostEqual(changed["frequency_hz"] / original["frequency_hz"], 2 / 3, places=10)
        self.assertNotEqual(changed["wav_sha256"], original["wav_sha256"])
        self.assertNotEqual(changed["c_sha256"], original["c_sha256"])

    def test_keyboard_harmonics_reflect_topology_and_are_not_fixed_pitch_c(self):
        base = synth_artifacts(ORIGINAL)
        asymmetric = synth_artifacts(ORIGINAL.replace(b"VT=0.5", b"VT=0.45"))
        for model in (base, asymmetric):
            raw = base64.b64decode(model["keyboard_fourier_f32le"], validate=True)
            self.assertEqual(len(raw), 8 * 256)
            self.assertEqual(model["keyboard_sha256"], hashlib.sha256(raw).hexdigest())
            amps = np.linalg.norm(np.frombuffer(raw, dtype="<f4").reshape(-1, 2), axis=1)
            self.assertGreater(float(amps[0]), .1)
            self.assertLess(float(amps.sum()), .601)
            self.assertEqual(model["scope"], "fixed_pitch_audio_tap")
            self.assertEqual(model["keyboard_scope"], "transposed_steady_cycle_browser_only")
        self.assertNotEqual(base["keyboard_sha256"], asymmetric["keyboard_sha256"])
        harmonics = np.frombuffer(base64.b64decode(asymmetric["keyboard_fourier_f32le"]), dtype="<f4")
        self.assertGreater(float(np.linalg.norm(harmonics[2:4])), .01)

    def test_unsupported_input_never_returns_artifacts(self):
        for bad in [
            ORIGINAL.replace(b"ramp 0 SCH", b"square 0 SCH"),
            ORIGINAL.replace(b"ramp 0 SCH", b"0 ramp SCH"),
            ORIGINAL.replace(b".end", b".include single_reference.lib\n.end"),
            ORIGINAL.replace(b"VH=0.1", b"VH=0"),
            ORIGINAL.replace(b".end", b"Rextra square 0 1k\n.end"),
            ORIGINAL + b"*" * 8192,
        ]:
            with self.subTest(length=len(bad)), patch(
                    "app.subprocess.run", side_effect=AssertionError("No uploaded deck execution")):
                status, data = self.post(bad)
                self.assertEqual(status, 422, data)
                expected = (b"SPICE model file directive" if b".include " in bad
                            else b"Unsupported Schmitt oscillator: ")
                self.assertTrue(data.startswith(expected), data)
                self.assertNotIn(b"c_source", data)
                self.assertNotIn(b"wav_sha256", data)

    def test_passive_netlist_stays_on_existing_path(self):
        status, data = self.post(b"R1 in out 10k\nC1 out 0 100n\n")
        self.assertEqual(status, 200, data)
        self.assertIn("netlist", json.loads(data))
        self.assertNotIn("wav", json.loads(data))

    @unittest.skipUnless(shutil.which("cc"), "C compiler required")
    def test_exported_c_reproduces_exact_wav_on_this_host(self):
        class Phase(c.Structure):
            _fields_ = [("phase", c.c_double)]

        data = synth_artifacts(ORIGINAL)
        with TemporaryDirectory() as tmp:
            source, lib = Path(tmp)/"voice.c", Path(tmp)/"voice.so"
            source.write_text(data["c_source"])
            subprocess.run(["cc", "-std=c99", "-Wall", "-Wextra", "-Werror",
                            "-shared", "-fPIC", str(source), "-o", str(lib)], check=True)
            native = c.CDLL(str(lib))
            native.schmitt_audio_init.argtypes = [c.POINTER(Phase), c.c_uint]
            native.schmitt_audio_init.restype = c.c_int
            native.schmitt_audio_next.argtypes = [c.POINTER(Phase)]
            native.schmitt_audio_next.restype = c.c_double
            phase = Phase()
            self.assertEqual(native.schmitt_audio_init(c.byref(phase), 48000), 1)
            with wave.open(BytesIO(base64.b64decode(data["wav"])), "rb") as reader:
                pcm = np.frombuffer(reader.readframes(96000), dtype="<i2")
            error = 0
            for i, value in enumerate(pcm):
                actual = native.schmitt_audio_next(c.byref(phase))
                self.assertTrue(math.isfinite(actual))
                quantized = round(actual * min(1, i / 720, (len(pcm) - 1 - i) / 720) * 32767)
                error = max(error, abs(quantized - int(value)))
            self.assertLessEqual(error, 1)
