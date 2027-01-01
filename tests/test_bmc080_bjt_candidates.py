"""Manufacturer candidate numbering does not approve native PCB or sub-domain gain."""
import json
from hashlib import sha256
from unittest import TestCase

from scripts.check_bmc080_bjt_candidates import ROOT,PRIOR,HASHES,PINS,GAINS,validate_candidate_map


class BMC080BJTCandidateTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc080-bjt-candidates-769.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"b28fa4dfc6e442e2bedbbda865e94fe39b5a5a22939cae23d2f405e09af11c94")
        r=json.loads(raw)
        self.assertEqual((r["visible_review_sha256"],r["candidate_pdf_sha256"]),(PRIOR,HASHES))
        self.assertEqual(r["candidate_pin_roles"],PINS)
        self.assertEqual(r["candidate_hFE_table_at_VCE_magnitude_1V_25C"],GAINS)
        self.assertEqual(r["minimum_documented_gain_test_collector_current_a"],.0001)
        self.assertEqual(len(r["source_logical_nodes_translated_to_candidate_numbers_only"]),4)
        self.assertEqual(r["source_logical_nodes_translated_to_candidate_numbers_only"]["control"],
                         {"1":"sink_base","2":"cutoff_sum","3":"gnd"})
        self.assertTrue(r["gain_below_100uA_and_other_VCE_not_inferred"])
        self.assertFalse(r["native_PCB_footprint_and_fitted_manufacturer_qualified"])
        self.assertFalse(r["actual_current_control_transfer_qualified"])

    def test_pin_mutations(self):
        self.assertTrue(validate_candidate_map(PINS))
        with self.assertRaises(ValueError):validate_candidate_map({"1":"C","2":"B","3":"E"})
        with self.assertRaises(ValueError):validate_candidate_map({"1":"E","2":"B"})
