"""Forced output port actual DC/AC observations and phase refusal."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_vcf4p_output import ROOT,TL072_SHA,target


class LenVCF4POutputTests(TestCase):
    def test_actual_DC_and_AC(self):
        raw=(ROOT/"database/source-revision-audits/len-vcf4p-output-525.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"5f5356697a064acc9a47b8580adbb267483fca63fc2eb3512c1a21320c0e6a24")
        r=json.loads(raw)
        self.assertEqual(r["model_sha256"],TL072_SHA)
        self.assertEqual((r["dc_observations"],r["dc_cases_passed"],r["ac_observations"],r["ac_passes"]),(303,3,30,21))
        self.assertLess(max(x["max_error_V"] for x in r["dc_rows"]),.000424)
        self.assertGreater(r["wrong_feedback_negative_control_max_error_V"],1.818)
        self.assertEqual({v["frequency_hz"] for v in r["ac_rows"] if not v["pass"]},{20000,40000,60000})
        self.assertTrue(all(v["phase_error_deg"]>2 for v in r["ac_rows"] if not v["pass"]))
        self.assertEqual(r["original_attempt"],"original_execution_refused")
        self.assertFalse(r["SSI2140_output_qualified"])
        self.assertFalse(r["actual_input_buffer_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_output_gain(self):
        self.assertAlmostEqual(target(10000),(1+160/30)*10/11)
