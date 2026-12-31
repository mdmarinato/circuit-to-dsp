"""Forced-port output DC observation receipt and independent gain check."""
from hashlib import sha256
import json
from unittest import TestCase
import numpy as np
from scripts.check_len_vco2131_output_dc import ROOT,TL074_SHA,CHANNELS,LOADS,reference


class LenVCO2131OutputDCTests(TestCase):
    def test_original_output_DC(self):
        raw=(ROOT/"database/source-revision-audits/len-vco2131-output-dc-514.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"fb807c81c9ec2c24eff0358f5b7c18fcd0e9f44e0b5d5a1e38c3ced71ce19759")
        r=json.loads(raw)
        self.assertEqual(r["model_sha256"],TL074_SHA)
        self.assertEqual((r["observations"],r["passed_cases"]),(1212,12))
        self.assertEqual({(x["channel"],x["load_ohm"]) for x in r["rows"]},{(c,l) for c in CHANNELS for l in LOADS})
        self.assertLess(max(x["max_error_V"] for x in r["rows"]),.000195)
        self.assertGreater(r["wrong_feedback_negative_control_max_error_V"],.01)
        self.assertFalse(r["SSI2131_outputs_qualified"])
        self.assertFalse(r["SN74HCS74_output_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_independent_output_load_divider(self):
        np.testing.assert_allclose(reference([0,.5,1],10000),np.array([5,0,-5])*10/11)
