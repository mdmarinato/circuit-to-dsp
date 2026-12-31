"""Exact DRC label and thermal subject matching while preserving all issues."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_vco2131_drc_attribution import ROOT,PARTITION_SHA,DRC_SHA


class LenVCO2131DRCAttributionTests(TestCase):
    def test_original_drc_attribution(self):
        raw=(ROOT/"database/source-revision-audits/len-vco2131-drc-attribution-513.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"fac4aa6531a852e30a205cb6b9ac7e325bf187d8b7fd39f2903f2a337b8ec068")
        r=json.loads(raw)
        self.assertEqual((r["partition_sha256"],r["original_DRC_sha256"]),(PARTITION_SHA,DRC_SHA))
        self.assertEqual(len(r["board_outlines_mm"]),3)
        self.assertEqual([x["same_label_pins"] for x in r["mating_pairs"]],[7,10,8,5])
        self.assertEqual(len(r["mating_label_unconnected"]),30)
        self.assertEqual(r["unconnected_cross_outline_anchor_count"],28)
        self.assertEqual((r["parity_label_pair_matches"],r["parity_subject_pad_matches"],r["unique_bound_subject_pads"]),(106,106,100))
        self.assertFalse(r["unbound_warning_subject_items"])
        self.assertFalse(r["unbound_literal_contact_ids"])
        self.assertEqual({x["items"][-1] for x in r["starved_thermal_errors"]},{"PTH pad S [GND] of J4","PTH pad S [GND] of J8"})
        self.assertTrue(r["repeated_DRC_label_region_multiset_equal"])
        self.assertEqual(len(r["second_run_reported_anchors"]),30)
        self.assertTrue(r["all_original_issues_retained"])
        self.assertFalse(r["copper_certified"])
        self.assertFalse(r["physical_mating_verified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
