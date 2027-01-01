"""One-input-over-rail conditional rule is not a blanket comparator failure."""
import json
from unittest import TestCase
from scripts.check_bmc072_lm339_candidate import ROOT,SHA,PINS
class BMC072LM339CandidateTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc072-lm339-candidate-1146.json").read_text())
        self.assertEqual(r["candidate_pdf_sha256"],SHA)
        self.assertEqual(r["candidate_pins"],json.loads(json.dumps(PINS)))
        self.assertEqual((len(r["rows"]),r["outside_both_25c_count"],r["outside_both_full_temp_count"],r["neither_input_in_range_count"],r["above_rail_with_other_in_range_count"]),(216,36,36,0,20))
        self.assertEqual((r["within_offset_25c_count"],r["within_offset_full_temp_count"]),(18,18))
        self.assertTrue(r["candidate_one_input_can_exceed_vcc_if_other_in_range"])
        self.assertFalse(r["actual_input_bias_offset_loaded_supply_and_propagation_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
