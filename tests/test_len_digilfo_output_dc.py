"""Static nominal DAC forcing vs exact TL074 source paths, not actual analog DAC."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_len_digilfo_output_dc import ROOT,reference,deck

class LenDigiLFOOutputDCTest(TestCase):
    def test_exact_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-digilfo-output-dc-575.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"489dc8114c23e22c2bd2302f6624780d393e56e9b3908452e7ddcfe725c3be37")
        r=json.loads(raw);self.assertEqual((r["cases"],r["observations"],r["passes"]),(45,180,45))
        self.assertLess(max(x["max_error_V"]for x in r["rows"]),.00023)
        self.assertGreater(r["wrong_first_feedback_resistor_difference_V"],4.94)
        self.assertEqual(r["nominal_unloaded_full_scale_endpoints_V"],[-5.,5.2375])
        self.assertFalse(r["actual_DAC_reference_and_regulator_loaded_output_qualified"])
        self.assertFalse(r["exact_packaged_TL074BCN_qualified"]);self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_source_nominal_endpoints_and_mutant(self):
        v=reference((0,2048,4095),100000,5)
        self.assertAlmostEqual(v[0],10/3);self.assertAlmostEqual(v[1],-5*100/101)
        self.assertAlmostEqual(v[2],.12*100/101);self.assertAlmostEqual(v[3],5.2375*100/101)
        a=deck("MODEL",(0,2048,4095),100000,5)
        self.assertEqual([x.replace("Rfb1 amp1 minus1 30000","Rfb1 amp1 minus1 60000")for x in a],deck("MODEL",(0,2048,4095),100000,5,True))
