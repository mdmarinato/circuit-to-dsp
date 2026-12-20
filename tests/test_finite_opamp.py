"""Check the optional pole against a closed form, ngspice and a wrong-bandwidth control."""

import hashlib
import tempfile
import unittest
from pathlib import Path

import numpy as np

from circuit2dsp.opamp import DominantPole
from circuit2vult.automatic import convert
from circuit2vult.validate import compare_filter
from scripts.spice_decks import ac_responses

ROOT = Path(__file__).resolve().parents[1]
MODEL = DominantPole(100000, 1000000)
FOLLOWER = ".netlist\nR1 in 0 1meg\nO1 out out in\nR2 out 0 10k\n.end\n"


class FiniteAmplifierTests(unittest.TestCase):
    def test_closed_loop_formula(self):
        hz = np.array([20, 10000, 300000, 1000000])
        reference = ac_responses({"buffer": FOLLOWER}, hz, opamp=MODEL)["buffer"]
        ideal = 1 / (1 + 1 / MODEL.gain + 1j * hz / MODEL.gbw_hz)
        np.testing.assert_allclose(reference, ideal, rtol=1e-7)
        self.assertTrue(compare_filter("buffer", FOLLOWER, opamp=MODEL).passou)

    def test_export_and_wrong_bandwidth(self):
        path = ROOT / "examples/sallen_key.cir"
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            result = convert(path, out, opamp=MODEL)
            self.assertEqual(result["status"], "passed")
            data = result["measurement"]
            self.assertEqual(data["opamp"]["pole_hz"], 10)
            self.assertEqual(len(data["points"]), 64)
            reference = (out / "reference.sp").read_bytes()
            self.assertEqual(
                data["reference_sha256"], hashlib.sha256(reference).hexdigest()
            )
            source = (out / "Circuit.vult").read_text()
            self.assertIn("Single-pole", source)
            wrong = compare_filter(
                "wrong", path.read_text(), source, opamp=DominantPole(100000, 100000)
            )
            self.assertFalse(wrong.passou)
            self.assertGreater(wrong.detalhes["errors"]["max_phase_deg"], 0.1)

    def test_multiple_amplifiers_and_user_names(self):
        deck = """.netlist
R_o1 in pole_o1 10k
C_o1 pole_o1 0 1n
O1 raw_o1 raw_o1 pole_o1
O2 out out raw_o1
R2 out 0 10k
.end
"""
        self.assertTrue(compare_filter("cascade", deck, opamp=MODEL).passou)

    def test_reject_missing_device_and_invalid_settings(self):
        for params in [(1, 10), (1e5, 0), (1e5, np.nan), (np.inf, 1e6)]:
            with self.assertRaises(ValueError):
                DominantPole(*params)
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ValueError, "requires a linear"):
                convert(ROOT / "examples/rc_low_pass.cir", Path(directory), opamp=MODEL)
            self.assertFalse(list(Path(directory).iterdir()))
