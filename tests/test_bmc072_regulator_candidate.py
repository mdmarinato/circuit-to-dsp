"""Candidate supply tolerance does not resolve original threshold discrepancy."""
import json
from unittest import TestCase
from scripts.check_bmc072_regulator_candidate import ROOT,SHA
class BMC072RegulatorCandidateTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc072-regulator-candidate-1151.json").read_text())
        self.assertEqual(r["candidate_datasheet_sha256"],SHA)
        self.assertEqual(r["candidate_pin_roles"],{"1":"VOUT","2":"GND","3":"VIN"})
        self.assertEqual(r["candidate_full_range_output_v_7to20v_1to40mA"],[4.75,5.25])
        self.assertEqual(r["conditional_ideal_drawn_threshold_v_if_candidate_bounds_held"],[4.75/101,5.25/101])
        self.assertLess(max(r["conditional_ideal_drawn_threshold_v_if_candidate_bounds_held"]),.12)
        self.assertFalse(r["actual_regulator_current_headroom_ESR_load_placement_and_fitted_part_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
