"""Use candidate numbered NOR roles without inventing a 12 V data-sheet row."""
import json
from unittest import TestCase
from scripts.check_bmc071_cd4001_candidate import ROOT,SHA,GATES,TABLE
class BMC071CD4001CandidateTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc071-cd4001-candidate-1134.json").read_text())
        self.assertEqual(r["candidate_pdf_sha256"],SHA)
        self.assertEqual(r["candidate_orderable"],"CD4001BE")
        self.assertEqual([tuple(q["input_pins"]+[q["output_pin"]])for q in r["candidate_gate_roles"]],list(GATES))
        self.assertEqual(r["candidate_power_pins"],{"7":"VSS","14":"VDD"})
        self.assertEqual(r["tabulated_conditions"],TABLE)
        self.assertFalse(r["12v_direct_guaranteed_threshold_and_source_current_table_row_present"])
        self.assertFalse(r["actual_fitted_4001_variant_powerup_delay_release_order_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
