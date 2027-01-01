"""Candidate numbered roles do not certify the fitted pinout."""
import json
from unittest import TestCase
from scripts.check_bmc115_bjt_candidates import ROOT,measure
class BMC115BJTCandidateTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc115-bjt-candidates-1077.json").read_text())
        self.assertEqual(r,measure())
        self.assertEqual(r["candidate_pin_roles"],{"1":"E","2":"B","3":"C"})
        self.assertEqual(r["candidate_numbered_only"]["control"],{"1":"sink_base","2":"control_sum","3":"pnp_collector"})
        self.assertTrue(r["single_column_graph_below_first_gain_test"])
        self.assertFalse(r["fitted_manufacturer_and_numbered_board_connectivity_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
