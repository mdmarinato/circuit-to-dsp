"""Sparse candidate datasheet bounds do not qualify generic modeled current."""
import json
from unittest import TestCase
from scripts.check_bmc114_diode_candidates import ROOT,HASHES
class BMC114DiodeCandidateTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc114-diode-candidates-1061.json").read_text())
        self.assertEqual(r["candidate_sha256"],HASHES)
        self.assertEqual(r["original_unsuffixed_zener_label"],"1N4733")
        z=r["vishay_1N4733A"]
        self.assertEqual((z["zener_test_a"],z["knee_test_a"],z["nominal_zener_v_at_49mA"]),(.049,.001,5.1))
        self.assertLess(r["generic_zener_peak_conditional_a"],z["knee_test_a"])
        self.assertLess(r["generic_ladder_peak_conditional_a"],r["tipsemi_1N60P"]["min_forward_a_at_1v"])
        self.assertTrue(r["generic_zener_below_candidate_knee_test_current"])
        self.assertFalse(r["actual_vendor_grade_dynamic_laws_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
