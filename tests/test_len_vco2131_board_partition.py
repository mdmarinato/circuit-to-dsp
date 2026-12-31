"""Pinned board pad partition, breakout semantics and retained refusals."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_vco2131_board_partition import ROOT,HASHES,LEDGER_SHA,DRC_SHA


class LenVCO2131BoardPartitionTests(TestCase):
    def test_original_common_partition(self):
        raw=(ROOT/"database/source-revision-audits/len-vco2131-board-partition-512.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"5ee8bbcbfd9b12608f35ed41912af6486c56ec1a93cc793addec159d32deeb0f")
        r=json.loads(raw);p=r["partition"]
        self.assertEqual(r["board_sha256"],HASHES["VCO-2131.kicad_pcb"])
        self.assertEqual((r["ledger_sha256"],r["drc_sha256"]),(LEDGER_SHA,DRC_SHA))
        self.assertEqual((p["common_contacts"],p["exact_label_matches"],p["partition_count"]),(360,260,87))
        self.assertEqual(len(p["renamed_label_pairs"]),49)
        self.assertEqual(r["numbered_physical_pads"],374)
        self.assertEqual(len(p["same_net_duplicate_pads"]),14)
        self.assertEqual({(x["ref"],x["pin"],x["pad_count"]) for x in p["same_net_duplicate_pads"]},{("U8",str(i),2) for i in range(1,15)})
        self.assertEqual(r["anonymous_counts"],{"np_thru_hole":4,"thru_hole":11})
        self.assertEqual(r["repeated_mounting_hole_references"],{"REF**":4})
        self.assertTrue(p["bijective_common_partition"])
        self.assertTrue(r["original_strict_refusal_retained"])
        self.assertEqual(r["original_DRC_exit"],5)
        self.assertEqual(len(r["negative_controls"]),6)
        self.assertTrue(all(x["refused"] for x in r["negative_controls"]))
        self.assertFalse(r["copper_certified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
