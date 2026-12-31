"""Board's named contact partition diagnostic; no strict gate promotion."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_vcf_sv_board_partition import ROOT,LEDGER_SHA,DRC_SHA

class LenVCFSVBoardPartitionTests(TestCase):
    def test_actual_original_board_partition(self):
        raw=(ROOT/"database/source-revision-audits/len-vcf-sv-board-partition-477.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"e5b0c929cc2fa46302fb9e77907873d09b0d451a860c0051973b0277777a6b64")
        r=json.loads(raw);p=r["partition"]
        self.assertEqual(r["ledger_sha256"],LEDGER_SHA)
        self.assertEqual(r["drc_sha256"],DRC_SHA)
        self.assertEqual(r["source_total_numbered_contacts"],229)
        self.assertEqual(r["board_total_numbered_physical_pad_labels"],236)
        self.assertEqual(p["common_numbered_contacts"],227)
        self.assertEqual(p["literal_label_matches"],165)
        self.assertEqual(p["different_label_matches_by_partition"],62)
        self.assertEqual(p["common_net_partitions"],57)
        self.assertEqual(len(p["aliases"]),23)
        self.assertEqual(len(p["same_net_duplicate_pads"]),9)
        self.assertEqual(p["source_excluded_missing_contacts"],[["RT1","1"],["RT1","2"]])
        self.assertTrue(p["bijective_partition_on_common_contacts"])
        self.assertEqual(len(r["negative_controls"]),5)
        self.assertTrue(all(v["refused"] for v in r["negative_controls"]))
        self.assertEqual(r["original_unconnected_items"],15)
        self.assertTrue(r["original_strict_refusal_retained"])
        self.assertFalse(r["copper_continuity_verified"])
        self.assertFalse(r["RT1_installed_verified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
