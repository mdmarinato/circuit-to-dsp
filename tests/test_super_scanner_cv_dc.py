"""Original bipolar R1 crossfade, not a grounded attenuator."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_super_scanner_cv_dc import ROOT,reference,deck

class SuperScannerCVTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-scanner-cv-dc-595.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"0e5f6937feb6d6587486f038d36c025a4286ac741ceceb45119bf2d0bd823880")
        r=json.loads(raw);self.assertEqual((r["cases"],r["passes"]),(81,60))
        self.assertEqual(sum(v["ideal_linear_interval_exceeded"]for v in r["rows"]),21)
        self.assertTrue(all(v["ideal_linear_interval_exceeded"]for v in r["rows"]if not v["pass"]))
        self.assertGreater(r["wrong_grounded_R1_error_V"],3)
        self.assertFalse(r["actual_TL072CD_grade_and_installed_device_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_crossfade_reference(self):
        a=reference(3,0,0,0);b=reference(3,0,1,0)
        self.assertAlmostEqual(a[3],-b[3])
        self.assertAlmostEqual(reference(3,0,.5,0)[3],0)
        self.assertIn("Vshort1top minusB cvw 0",deck("MODEL",3,0,1,0))
