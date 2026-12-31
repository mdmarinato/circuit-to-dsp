"""Forced source resistance and electrical positions are explicitly conditional."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_super_vcas_attenuverter import ROOT, reference

class SuperVCAsAttenuverterTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-vcas-attenuverter-635.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"0c3bef89768966c67fa3933618e9b8d3cad903ebc76fb55deaf02156e1a0516b")
        r=json.loads(raw)
        self.assertEqual((r["cases"],r["passes"]),(75,75))
        self.assertIsNone(r["rotary_actual_taper_and_tolerance"])
        self.assertGreater(r["wrong_R27_error"],r["limit"])
        self.assertFalse(r["actual_TL074_and_V2164_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])

    def test_signed_endpoints_and_midpoint(self):
        self.assertAlmostEqual(reference(0,5,1000)[2],-4.464285714285714)
        self.assertAlmostEqual(reference(.5,5,1000)[2],0.)
        self.assertAlmostEqual(reference(1,5,1000)[2],4.5045045045045045)
