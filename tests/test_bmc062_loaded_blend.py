"""Loaded dividers are not the simplified unloaded description."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc062_loaded_blend import ROOT,reference

class BMC062LoadedBlendTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc062-loaded-blend-656.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"a58ffc8686242c50a3cce65d3b2e5366a44c26d5aa3f4be3a09d857d5fbb22ac")
        r=json.loads(raw)
        self.assertEqual((r["cases"],r["passes"]),(120,120))
        self.assertAlmostEqual(r["loaded_endpoint_divider_V_per_V"],1/3)
        self.assertEqual(r["loaded_midpoint_divider_V_per_V"],.25)
        self.assertGreater(r["wrong_second_feedback_100k_error_V"],.29)
        self.assertIsNone(r["actual_installed_feedback_ohm"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])

    def test_dual_input_boundary(self):
        self.assertEqual(reference(0.,0.,100000.,(1.,0.))[4],0.)
        self.assertAlmostEqual(reference(.5,0.,100000.,(1.,1.))[3],1.1)
        self.assertEqual(reference(.5,0.,100000.,(1.,-1.))[3],0.)
