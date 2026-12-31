"""DRC same-label anchors and exact parity subjects do not waive copper."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_fx_drc_attribution import ROOT,PARTITION_SHA,DRC_SHA

class LenFXDRCAttributionTest(TestCase):
    def test_exact_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-fx-drc-attribution-552.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"e8196eac5de7d3a191efc2580a2bbb6851efcd9b4b751fa2c5735b2eaa762c2f")
        r=json.loads(raw);self.assertEqual(r["partition_sha256"],PARTITION_SHA);self.assertEqual(r["DRC_sha256"],DRC_SHA)
        self.assertEqual([x["same_number_label_count"]for x in r["candidate_same_number_mating_pairs"]],[9,6])
        self.assertEqual(r["unconnected_cross_outline_anchor_count"],14)
        for key in ("original_unconnected_reports","second_run_reported_anchors"):
            u=[x for x in r[key]if not x["cross_outline_verified_by_anchor"]]
            self.assertEqual([(x["label"],x["regions"])for x in u],[("GND",[None,None])])
        self.assertTrue(r["repeated_DRC_label_region_multiset_equal"])
        self.assertEqual((r["parity_exact_renamed_contact_count"],r["parity_exact_A1_missing_pad_count"]),(38,13))
        self.assertEqual(r["field_warning_counts"],{"Datasheet":60})
        self.assertTrue(r["all_original_issues_retained"]);self.assertFalse(r["copper_certified"]);self.assertFalse(r["physical_mating_verified"])
