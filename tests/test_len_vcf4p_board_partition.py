"""Bound original board contacts and explicitly excluded decouplers."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_vcf4p_board_partition import ROOT,HASHES,LEDGER_SHA,DRC_SHA


class LenVCF4PBoardPartitionTests(TestCase):
    def test_common_contact_partition(self):
        raw=(ROOT/"database/source-revision-audits/len-vcf4p-board-partition-523.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"fa2a42363c644f37ac5b8d5492c8fa9434345c73b9c6a6d18e3aaccc3da32ca9")
        r=json.loads(raw);p=r["partition"]
        self.assertEqual(r["board_sha256"],HASHES["VCF-4P.kicad_pcb"])
        self.assertEqual((r["ledger_sha256"],r["drc_sha256"]),(LEDGER_SHA,DRC_SHA))
        self.assertEqual((p["common_contacts"],p["exact_label_matches"],p["partition_count"]),(194,124,48))
        self.assertEqual(len(p["renamed_label_pairs"]),24)
        self.assertEqual(p["source_excluded_missing_contacts"],[["C12","1"],["C12","2"],["C13","1"],["C13","2"]])
        self.assertEqual(r["numbered_physical_pads"],194)
        self.assertFalse(p["same_net_duplicate_pads"])
        self.assertEqual(r["repeated_padless_artwork"],{"G1":2,"G3":2})
        self.assertEqual(r["anonymous_counts"],{"np_thru_hole":4,"thru_hole":8})
        self.assertTrue(p["bijective_common_partition"])
        self.assertEqual(len(r["negative_controls"]),5)
        self.assertTrue(all(x["refused"] for x in r["negative_controls"]))
        self.assertFalse(r["excluded_decouplers_installed_verified"])
        self.assertFalse(r["copper_certified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
