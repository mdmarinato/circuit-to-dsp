"""Original connector/DRC attribution preserves uncertain GND anchor."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_vcf4p_drc_attribution import ROOT,PARTITION_SHA,DRC_SHA


class LenVCF4PDRCAttributionTests(TestCase):
    def test_original_DRC_attribution(self):
        raw=(ROOT/"database/source-revision-audits/len-vcf4p-drc-attribution-524.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"ee5ea631f477759cd07a8eafce63f04bda863204c65ef0b921e9999887c7148a")
        r=json.loads(raw)
        self.assertEqual((r["partition_sha256"],r["original_DRC_sha256"]),(PARTITION_SHA,DRC_SHA))
        self.assertEqual(len(r["board_outlines_mm"]),2)
        self.assertEqual(r["mating_pairs"],[{"references":["J12","J13"],"regions":[0,1],"same_label_pins":8}])
        self.assertEqual(r["unconnected_cross_outline_anchor_count"],7)
        self.assertEqual(len(r["mating_label_unconnected"]),8)
        self.assertEqual((r["parity_label_pair_matches"],r["parity_subject_pad_matches"],r["unique_bound_subject_pads"]),(70,70,70))
        self.assertFalse(r["unbound_warning_subject_items"])
        self.assertFalse(r["unbound_literal_contact_ids"])
        self.assertTrue(r["repeated_DRC_label_region_multiset_equal"])
        self.assertEqual(len(r["second_run_reported_anchors"]),8)
        self.assertFalse(r["copper_certified"])
        self.assertFalse(r["physical_mating_verified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
