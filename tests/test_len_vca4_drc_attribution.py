"""Exact Quad VCA DRC attribution and unresolved report items retained."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_vca4_drc_attribution import ROOT,PARTITION_SHA,DRC_SHA

class LenVCA4DRCAttributionTests(TestCase):
    def test_exact_original_drc_refusals(self):
        raw=(ROOT/"database/source-revision-audits/len-vca4-drc-attribution-492.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"f2b5b5f67163b4bdfd17dd20b574a770eab3e90e892ccfae34c95822556f7250")
        r=json.loads(raw)
        self.assertEqual(r["partition_sha256"],PARTITION_SHA)
        self.assertEqual(r["original_DRC_sha256"],DRC_SHA)
        self.assertEqual([v["same_label_pins"] for v in r["mating_pairs"]],[23,16,4])
        self.assertEqual(len(r["mating_label_unconnected"]),43)
        self.assertEqual(r["unconnected_cross_outline_anchor_count"],41)
        self.assertEqual(r["parity_label_pair_matches"],100)
        self.assertEqual(r["parity_subject_pad_matches"],96)
        self.assertEqual(r["unique_bound_subject_pads"],87)
        self.assertEqual(len(r["unbound_warning_subject_items"]),4)
        self.assertEqual(len(r["unbound_literal_contact_ids"]),4)
        self.assertEqual(r["datasheet_field_warnings"],{"Datasheet":108})
        self.assertEqual(len(r["starved_thermal_errors"]),1)
        self.assertEqual(r["original_DRC_exit"],5)
        self.assertTrue(r["all_original_issues_retained"])
        self.assertFalse(r["copper_certified"])
        self.assertFalse(r["physical_mating_verified"])
