"""Both original R1 alternatives remain explicit and conditional."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_super_vcas_reference_budget import ROOT, reference

class SuperVCAsReferenceBudgetTest(TestCase):
    def test_exact_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-vcas-reference-budget-631.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"d351958716a5d05d42ecb50386db4fbb876ff5c07b0259db6269d84d9f54355a")
        r=json.loads(raw)
        self.assertEqual((r["cases"],r["numeric_passes"],r["positive_residual_current_cases"]),(90,90,57))
        self.assertEqual(r["positive_residual_by_R1"],{"1000":30,"2000":27})
        self.assertIsNone(r["installed_R1_ohm"])
        self.assertFalse(r["CJ431_reference_pin_current_and_regulation_qualified"])
        self.assertFalse(r["TL072_buffer_and_negative_reference_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        self.assertGreater(r["wrong_R5_error"],r["limit"])

    def test_nominal_alternatives(self):
        self.assertAlmostEqual(reference(12,5,0,1000)[3],.00675)
        self.assertAlmostEqual(reference(12,5,0,2000)[3],.00325)
        self.assertLess(reference(4.9,5,0,2000)[3],0)
