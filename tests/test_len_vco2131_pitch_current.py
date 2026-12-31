"""Actual bounded pitch-current pocket and wrong-resistance control."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_vco2131_pitch_current import ROOT,TL074_SHA,reference


class LenVCO2131PitchCurrentTests(TestCase):
    def test_exact_pitch_current_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-vco2131-pitch-current-516.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"3a7db44014dcc4a5bb052a92d2db9aac1d39a829b46df690c8b7d37525f41c29")
        r=json.loads(raw)
        self.assertEqual(r["model_sha256"],TL074_SHA)
        self.assertEqual((len(r["rows"]),r["cases_passed"],r["observations"]),(24,24,168))
        self.assertLess(max(v["max_voltage_error_V"] for v in r["rows"]),.000151)
        self.assertLess(max(v["current_error_A"] for v in r["rows"]),3.051e-9)
        self.assertGreater(r["wrong_pitch_injection_resistor_current_error_A"],9.99e-6)
        self.assertTrue(r["HF_TRACK_branch_unmodeled"])
        self.assertFalse(r["actual_SSI2131_exponential_current_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_pitch_current_and_octave_switch_sign(self):
        self.assertAlmostEqual(reference("ground",(1,0,0,0,0,0),0)[-1]-reference("ground",(0,0,0,0,0,0),0)[-1],1e-5)
        self.assertAlmostEqual(reference("reference",(0,0,0,0,0,0),0)[-1]-reference("ground",(0,0,0,0,0,0),0)[-1],4e-5)
