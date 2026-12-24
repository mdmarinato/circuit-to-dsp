"""Exercise actual Vult against a closed-form voltage fixture, not media."""

from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from scripts.check_gate6_step_response import compare

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "fixtures/gate6/loaded-rc.cir"
DIGEST = "af290966d31890d519cd375dedf67ddaa5279e5c737b462577510aa45c4918c0"


class Gate6StepResponseTests(unittest.TestCase):
    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.directory = Path(work.name)
        self.capture = self.directory / "step.csv"

    def save(self, lag=0):
        t = np.arange(14001) * .5e-6 - .0025
        width = 80e-6
        tau = 100e-6 / 1.1
        vin = np.clip(t / width + .5, 0, 1)
        lead = np.maximum(t + width / 2 - lag, 0)
        tail = np.maximum(lead - width, 0)
        # Ramp difference through continuous KCL: tau*dV/dt + V = Vin/1.1.
        primitive = lambda x: x + tau * np.expm1(-x / tau)
        vout = (primitive(lead) - primitive(tail)) / (width * 1.1)
        wave = np.column_stack((t, .4 * vin + .02, .4 * vout - .015))
        np.savetxt(self.capture, wave, fmt="%.16g", delimiter=",",
                   header="time_s,in_v,out_v", comments="")

    def test_hash_and_topology_refuse_before_reading_capture(self):
        with self.assertRaisesRegex(ValueError, "locked SHA-256"):
            compare(self.capture, MODEL, "0" * 64)
        unloaded = self.directory / "unloaded.cir"
        data = MODEL.read_bytes().replace(b"Rload out 0 10000\n", b"")
        unloaded.write_bytes(data)
        with self.assertRaisesRegex(ValueError, "loaded RC topology"):
            compare(self.capture, unloaded, sha256(data).hexdigest())

    @unittest.skipUnless(shutil.which("node") and (ROOT / "node_modules/.bin/vultc").is_file(),
                         "locked Vult/Node toolchain missing")
    def test_cli_analog_ramp_reference_and_delayed_output_control(self):
        self.save()
        command = [sys.executable, "-m", "scripts.check_gate6_step_response", str(self.capture),
                   "--netlist", str(MODEL), "--expected-netlist-sha256", DIGEST]
        positive = json.loads(subprocess.check_output(command, text=True, timeout=30))
        self.assertEqual(positive["netlist_sha256"], DIGEST)
        self.assertEqual(positive["compared_samples"], 61)
        self.assertEqual(positive["sample_rate_hz"], 48000)
        self.assertTrue(positive["within_numeric_limit"], positive)
        self.assertEqual(positive["acceptance"], "not_assessed")

        self.save(lag=80e-6)
        delayed = json.loads(subprocess.check_output(command, text=True, timeout=30))
        self.assertEqual(delayed["compiled_js_sha256"], positive["compiled_js_sha256"])
        self.assertFalse(delayed["within_numeric_limit"], delayed)
        self.assertGreater(delayed["normalized_rms_error"], .08)
        self.assertEqual(delayed["acceptance"], "not_assessed")


if __name__ == "__main__":
    unittest.main()
