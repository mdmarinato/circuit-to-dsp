"""Exercise the bounded two-timer circuit through HTTP and compiled output."""

import base64
import ctypes as c
from hashlib import sha256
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
from circuit2vult.timer_pair import compile_timer_pair, trigger_division
from circuit2vult.timer_pair_audio import timer_pair_artifacts

SOURCE = (Path(__file__).resolve().parents[1]
          / "fixtures/factory/two-timer-oscillator.cir").read_bytes()


class TimerPairTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server = HTTPServer(("127.0.0.1", 0), ConverterHandler)
        cls.addClassCleanup(server.server_close)
        cls.address = server.server_address
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        cls.addClassCleanup(worker.join)
        cls.addClassCleanup(server.shutdown)

    def post(self, data, mount=""):
        conn = HTTPConnection(*self.address, timeout=10)
        try:
            conn.request("POST", mount + "/circuit-graph", data, {"Content-Type": "text/plain"})
            r = conn.getresponse()
            self.assertEqual(r.getheader("Cache-Control"), "no-store")
            return r.status, r.read()
        finally:
            conn.close()

    def test_literal_mutations_affect_audio_not_just_metadata(self):
        a = SOURCE
        b = SOURCE.replace(b"50k", b"19k").replace(b"V1 vcc", b"Vsup vcc")
        results = []
        for data, mount in ((a, ""), (b, "/circuit2vult")):
            with patch("app.subprocess.run", side_effect=AssertionError("Uploaded circuit execution")):
                status, payload = self.post(data, mount)
            self.assertEqual(status, 200, payload)
            result = json.loads(payload)
            self.assertEqual(result["scope"], "ideal_two_timer_fixed_pitch")
            self.assertEqual(result["source_sha256"], sha256(data).hexdigest())
            self.assertEqual(result["c_sha256"], sha256(result["c_source"].encode()).hexdigest())
            self.assertEqual(result["wav_sha256"], sha256(base64.b64decode(result["wav"])).hexdigest())
            self.assertNotIn("keyboard_fourier_f32le", result)
            self.assertNotIn("dry_wav", result)
            results.append(result)
        self.assertEqual([r["trigger_division"] for r in results], [2, 1])
        self.assertAlmostEqual(results[0]["clock_hz"], results[1]["clock_hz"])
        self.assertAlmostEqual(results[0]["frequency_hz"] * 2, results[1]["frequency_hz"])
        self.assertNotEqual(results[0]["wav_sha256"], results[1]["wav_sha256"])
        self.assertNotEqual(results[0]["c_sha256"], results[1]["c_sha256"])
        # Recognition must not depend on net names, row order, or filename.
        title, *body, end = a.splitlines()
        renamed = b"\n".join([title, *reversed(body), end])
        self.assertEqual(compile_timer_pair(renamed), compile_timer_pair(a))

    def test_invalid_wiring_and_directives_are_blocked(self):
        for bad in [
            SOURCE.replace(b"pulse_timing clock out", b"pulse_timing timing out"),
            SOURCE.replace(b"clock vcc 0 C2D_ASTABLE", b"clock 0 0 C2D_ASTABLE"),
            SOURCE.replace(b"V1 vcc 0", b"V1 0 vcc"),
            SOURCE.replace(b"clock out vcc", b"clock clock vcc"),
            SOURCE.replace(b"CP pulse_timing 0", b"CP timing 0"),
            SOURCE.replace(b".end", b".include custom.lib\n.end"),
            SOURCE.replace(b"50k", b"1e999"),
            SOURCE + b"*" * 8192,
        ]:
            with self.subTest(circuit=bad[:350]):
                with patch("app.subprocess.run", side_effect=AssertionError("Uploaded circuit execution")):
                    status, reply = self.post(bad)
                self.assertEqual(status, 422, reply)
                self.assertNotIn(b"wav_sha256", reply)
                self.assertNotIn(b"c_source", reply)

    def test_coincident_edge_precedes_a_new_trigger(self):
        self.assertEqual([trigger_division(1, width) for width in
                          (.99, 1, 1.01, 1.99, 2, 2.01)], [1, 1, 2, 2, 2, 3])

    @unittest.skipUnless(shutil.which("cc"), "C compiler required")
    def test_c_render_and_gate_match_the_release_candidate(self):
        class State(c.Structure):
            _fields_ = [("wait", c.c_uint32), ("phase", c.c_double), ("step", c.c_double)]
        model = compile_timer_pair(SOURCE)
        result = timer_pair_artifacts(SOURCE)
        with TemporaryDirectory() as directory:
            code, library = Path(directory) / "voice.c", Path(directory) / "voice.so"
            code.write_text(result["c_source"])
            subprocess.run(["cc", "-std=c99", "-Wall", "-Wextra", "-Werror", "-pedantic", "-O2",
                            "-shared", "-fPIC", str(code), "-lm", "-o", str(library)], check=True)
            lib = c.CDLL(str(library))
            lib.timer_pair_gate.argtypes, lib.timer_pair_gate.restype = [c.c_double], c.c_int
            lib.timer_pair_init.argtypes, lib.timer_pair_init.restype = [c.POINTER(State), c.c_double], c.c_int
            lib.timer_pair_next.argtypes, lib.timer_pair_next.restype = [c.POINTER(State)], c.c_double
            start, clock, width = model.first_fall, model.clock_period, model.pulse_width
            for time, state in [
                (start - 1e-7, 0), (start + 1e-7, 1), (start + clock + 1e-7, 1),
                (start + width + 1e-7, 0), (start + 2 * clock - 1e-7, 0),
                (start + 2 * clock + 1e-7, 1),
            ]:
                self.assertEqual(lib.timer_pair_gate(time), state)
            with wave.open(BytesIO(base64.b64decode(result["wav"])), "rb") as reader:
                self.assertEqual((reader.getnchannels(), reader.getsampwidth(), reader.getframerate(),
                                  reader.getnframes()), (1, 2, 48000, 96000))
                pcm = np.frombuffer(reader.readframes(96000), dtype="<i2")
            for rate in (44100, 48000, 96000):
                state = State()
                self.assertEqual(lib.timer_pair_init(c.byref(state), rate), 1)
                out = np.fromiter((lib.timer_pair_next(c.byref(state)) for _ in range(2 * rate)), float)
                self.assertTrue(np.isfinite(out).all())
                self.assertTrue(.1 < np.max(np.abs(out)) < .76)
                self.assertTrue(np.all(out[:math.ceil(start * rate)] == 0))
                if rate == 48000:
                    i = np.arange(len(out))
                    fade = np.minimum(1, np.minimum(np.maximum(0, i - math.ceil(start * rate)),
                                                   len(out) - 1 - i) / 576)
                    quantized = np.rint(out * fade * 32767).astype("<i2")
                    self.assertTrue(np.array_equal(quantized, pcm))
                # Use a windowed analysis well after startup. A raw gate is
                # intentionally not band-limited; the exported sound is.
                slab = out[rate // 2:rate + rate // 2]
                fft = np.abs(np.fft.rfft(slab * np.hanning(len(slab)))) ** 2
                self.assertLess(abs(int(np.argmax(fft)) - result["frequency_hz"]), 1)
                self.assertLess(float(fft[19000:].sum() / fft.sum()), 1e-8)


if __name__ == "__main__":
    unittest.main()
