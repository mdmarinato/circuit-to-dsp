"""Candidate 5V test conditions do not guarantee the actual source rail."""
import json
from unittest import TestCase
from scripts.check_bmc116_regulator_candidate import ROOT,SHA
class BMC116RegulatorCandidateTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc116-regulator-candidate-1093.json").read_text())
        self.assertEqual(r["candidate_datasheet_sha256"],SHA)
        self.assertEqual(r["candidate_pin_roles"],{"1":"VOUT","2":"GND","3":"VIN"})
        self.assertEqual(r["candidate_test_caps_f"],{"input":.33e-6,"output":.1e-6})
        self.assertEqual(r["source_visible_5v_pic_bypass_f"],1e-8)
        self.assertAlmostEqual(r["conditional_threshold_range_v_if_candidate_bounds_held"][0],4.75/11)
        self.assertFalse(r["actual_fitted_regulator_load_cap_placement_and_v5_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
