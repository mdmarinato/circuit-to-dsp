"""Recover the numerical conditioning issue without relaxing the original limit."""
import json
from unittest import TestCase
from scripts.check_bmc077_calibration_conditioning import ROOT,LIMIT
class BMC077CalibrationConditioningTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc077-calibration-conditioning-1158.json").read_text())
        self.assertEqual((len(r["rows"]),r["prior_passes"],r["conditioned_passes"],r["recovered_prior_refusals"],r["new_refusals"]),(120,74,120,46,0))
        self.assertEqual(r["original_limit_v"],LIMIT)
        self.assertTrue(all(q["conditioned_error_v"]<=LIMIT for q in r["rows"]))
        self.assertTrue(r["original_trim_feasibility_unchanged"])
        self.assertFalse(r["actual_TL072_headroom_fitted_values_and_physical_accuracy_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
