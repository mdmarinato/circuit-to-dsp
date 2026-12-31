"""Exact original board common partition, with no artwork or pad waiver."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_vca4_board_partition import ROOT,LEDGER_SHA,DRC_SHA

class LenVCA4BoardPartitionTests(TestCase):
    def test_exact_board_numbered_contact_partition(self):
        raw=(ROOT/"database/source-revision-audits/len-vca4-board-partition-491.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"b6e92cedf5d986f22aaa549b24a8e2d772677e35520f25046ec74fe62c506fb7")
        d=json.loads(raw);p=d["partition"]
        self.assertEqual(d["ledger_sha256"],LEDGER_SHA)
        self.assertEqual(d["drc_sha256"],DRC_SHA)
        self.assertEqual(d["net_codes_including_zero"],84)
        self.assertEqual(d["numbered_physical_pads"],414)
        self.assertEqual(p["common_contacts"],398)
        self.assertEqual(p["exact_label_matches"],307)
        self.assertEqual(p["partition_count"],83)
        self.assertEqual(len(p["renamed_label_pairs"]),36)
        self.assertEqual(len(p["same_net_duplicate_pads"]),16)
        self.assertEqual(d["duplicate_padless_artwork"],{"G2":3,"G4":3})
        self.assertTrue(p["bijective_common_partition"])
        self.assertTrue(all(v["refused"] for v in d["negative_controls"]))
        self.assertTrue(d["original_strict_refusal_retained"])
        self.assertFalse(d["copper_certified"])
        self.assertFalse(d["whole_circuit_DSP_qualified"])
