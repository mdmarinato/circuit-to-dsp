"""Check recognition, unsupported topology, and generated stereo exports."""

import base64
from ctypes import CDLL, POINTER, Structure, byref, c_double, c_float, c_uint
from hashlib import sha256
from http.client import HTTPConnection
from http.server import HTTPServer
from io import BytesIO
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from threading import Thread
import unittest
import wave

import numpy as np

from app import ConverterHandler
from circuit2vult.circuitjs_oscillator import decode_circuitjs, inspect_oscillator, oscillator_artifacts

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL = ROOT / "fixtures/falstad/relaxation-oscillator.ctz"


def nominal_text():
    return decode_circuitjs(ORIGINAL.read_bytes(), compressed=True)


class CircuitJSOscillatorTest(unittest.TestCase):
    def test_nominal_topology_not_filename_or_hash(self):
        raw = ORIGINAL.read_bytes()
        r = oscillator_artifacts(raw, compressed=True)
        self.assertEqual(r["source_sha256"], sha256(raw).hexdigest())
        self.assertAlmostEqual(r["frequency_hz"], 40.5867928984, places=8)
        self.assertEqual(r["timing_ohms"], 100500)
        self.assertEqual(r["reference"], "catalog_nominal_settings")
        self.assertEqual(r["vult_source"], (ROOT / "web/references/falstad_oscillator.vult").read_text())
        self.assertEqual(len(r["pin_evidence"]), 13)
        self.assertEqual(r["pin_evidence"][0]["nets"], ["timing", "positive_feedback", "audio_out"])
        changed = nominal_text().replace("3.9000000000000005e-8", "7.8e-8")
        second = oscillator_artifacts(changed.encode(), compressed=False)
        self.assertAlmostEqual(second["frequency_hz"], r["frequency_hz"] / 2, places=10)
        self.assertEqual(second["reference"], "no_saved_trace_for_variant")
        self.assertNotEqual(second["vult_sha256"], r["vult_sha256"])

    def test_rejects_unsupported_rows_and_electrical_changes(self):
        raw = nominal_text()
        for first, second in (
            ("432 368 8 5", "432 368 9 5"),
            ("416 208 8 5", "416 208 9 5"),
            ("w 416 160 416 208 0", "w 416 160 416 224 0"),
            ("w 400 272 432 272 0", "w 416 272 432 272 0"),
            ("211 432 368 512 368 0 1 8000 1", "211 432 368 512 368 0 1 8000 2"),
            ("R 128 496 128 464 0 0 40", "R 128 496 128 464 0 1 40"),
            ("1000000 0 0 100000", "1000000 0 0 1000"),
            ("0.001", "3.0"),
            ("0.005 Resistance", "0.007 Resistance"),
            ("r 304 432 208 432", "r 304 432 240 432"),
        ):
            mutated = raw.replace(first, second, 1)
            with self.subTest(first=first):
                self.assertNotEqual(raw, mutated)
                with self.assertRaises(ValueError):
                    inspect_oscillator(mutated)
        for bad in (b"", b"!!!", b"1"*4100, ORIGINAL.read_bytes().strip()+b"AAAA"):
            with self.assertRaises(ValueError):
                decode_circuitjs(bad, compressed=True)

    def test_stereo_wav_matches_compiled_c99(self):
        r = oscillator_artifacts(ORIGINAL.read_bytes(), compressed=True)
        wav = base64.b64decode(r["wav"])
        self.assertEqual(sha256(wav).hexdigest(), r["wav_sha256"])
        with wave.open(BytesIO(wav)) as f:
            self.assertEqual((f.getnchannels(), f.getsampwidth(), f.getframerate()), (2, 2, 48000))
            preview = np.frombuffer(f.readframes(f.getnframes()), dtype="<i2").reshape(-1, 2)
        with TemporaryDirectory() as tmp:
            c = Path(tmp) / "osc.c"
            lib = c.with_suffix(".so")
            c.write_text(r["c_source"])
            subprocess.run(["cc", "-O2", "-std=c99", "-shared", "-fPIC", c, "-lm", "-o", lib],
                           check=True, timeout=20)
            dll = CDLL(str(lib))
            class State(Structure):
                _fields_ = [("phase", c_double)]
            state = State()
            dll.circuitjs_init(byref(state))
            left, right = c_double(), c_double()
            expected = np.empty((len(preview),2))
            for i in range(len(preview)):
                dll.circuitjs_next(byref(state), byref(left), byref(right))
                expected[i] = left.value, right.value
        self.assertFalse(np.array_equal(preview[:,0],preview[:,1]))
        np.testing.assert_array_equal(preview[500:-500],np.rint((expected[500:-500] - 2.5)*32767*.16))
        edges = np.flatnonzero(np.diff(expected[:,0]>2.5).astype(bool))[1::2]
        self.assertAlmostEqual(48000 / np.mean(np.diff(edges)), r["frequency_hz"], delta=.02)

    def test_playable_audio_2_matches_independent_periodic_projection(self):
        r = oscillator_artifacts(ORIGINAL.read_bytes(), compressed=True)
        packed = base64.b64decode(r["keyboard_fourier_f32le"])
        self.assertEqual(sha256(packed).hexdigest(), r["keyboard_sha256"])
        shape = np.frombuffer(packed,dtype="<f4").reshape(-1,2)
        # Use numerical midpoint quadrature of the electrical C99 output,
        # not the analytic buffered_partials routine.
        n = 65536
        phase = (np.arange(n)+.5)*2/n
        high = phase < 1
        bias = 2.5 + np.where(high,2.5,-2.5)*r["bias_coupling"]
        fin = 5*high-bias
        cap = fin*(1-(1+r["beta"])*np.exp(-(phase-(~high))*r["half_period_s"]/r["tau_s"]))
        y = bias+r["bias_divider"]*(fin-cap)+cap-2.5
        k = np.arange(1,len(shape)+1)
        coefficients = np.fft.rfft(y)[1:len(shape)+1]/n*np.exp(-1j*np.pi*k/n)
        expected = 2*coefficients*(.6/sum(2*abs(coefficients)))
        np.testing.assert_allclose(shape[:,0]-1j*shape[:,1],expected,atol=3e-7,rtol=0)
        self.assertFalse(shape[::2].max() == 0)
        self.assertFalse(shape[1::2].any())
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            c = root / "voice.c"
            lib = root / "voice.so"
            c.write_text(r["voice_c_source"] + """
static SchmittNote note;
static SchmittKeys state;
int a4(void) {
    return schmitt_keys_prepare(&note, 69, 48000.0) &&
           schmitt_keys_init(&state, 48000.0) && schmitt_keys_on(&state, &note);
}
void stream(float *out, unsigned n) {
    for (unsigned i=0;i<n;i++) out[i]=(float)schmitt_keys_next(&state);
}
void release_note(void) { schmitt_keys_off(&state); }
""")
            subprocess.run(["cc","-O2","-std=c99","-shared","-fPIC",c,"-lm","-o",lib],check=True)
            dll = CDLL(str(lib))
            dll.stream.argtypes = (POINTER(c_float),c_uint)
            self.assertEqual(dll.a4(),1)
            samples = (c_float*12000)()
            dll.stream(samples,len(samples))
            y = np.ctypeslib.as_array(samples)[2400:]
            crossings = np.flatnonzero((y[:-1]<=0)&(y[1:]>0))
            frequency = 48000/np.mean(np.diff(crossings))
            self.assertAlmostEqual(frequency,440.,delta=.3)
            dll.release_note()
            dll.stream(samples,len(samples))
            self.assertFalse(np.ctypeslib.as_array(samples)[900:].any())

    def test_http_serves_only_verified_artifacts(self):
        raw = ORIGINAL.read_bytes()
        with HTTPServer(("127.0.0.1",0),ConverterHandler) as server:
            worker = Thread(target=server.serve_forever,daemon=True)
            worker.start()
            try:
                for route,body,status in (("/circuit-graph",raw,200),("/circuit2vult/circuit-graph",raw,200),
                                          ("/convert",raw,422),("/circuit-graph",b"broken",422)):
                    connection = HTTPConnection(*server.server_address, timeout=8)
                    try:
                        connection.request("POST",route,body,{"Content-Type":"application/vnd.circuitjs.ctz"})
                        result = connection.getresponse()
                        content = result.read()
                        self.assertEqual(result.status,status,content[:200])
                        if status == 200:
                            self.assertEqual(json.loads(content)["source_sha256"],sha256(raw).hexdigest())
                        else:
                            self.assertNotIn(b"vult_source",content)
                    finally:
                        connection.close()
            finally:
                server.shutdown()
                worker.join()
