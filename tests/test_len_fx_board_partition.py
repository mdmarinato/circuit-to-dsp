"""Conditional external ABE-01 socket routes and original board partition."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_fx_board_partition import ROOT,compare

class LenFXBoardPartitionTest(TestCase):
    def test_original_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-fx-board-partition-550.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"6bd07d7d23b39081f28049f0671565c51c6edb111d0f7cc3ec7fb0ae6f39c33c")
        r=json.loads(raw);o=r["comparison"]
        self.assertEqual((o["common_contacts"],o["partition_count"],o["literal_label_matches"]),(193,42,155))
        self.assertEqual(len(o["external_A1_socket_routes"]),13)
        self.assertEqual(o["external_A1_socket_routes"][-1]["exact_literal_net"],"+8V")
        self.assertEqual(r["literal_common_component_value_differences"],[])
        self.assertTrue(all(v["refused"]for v in r["negative_controls"]))
        self.assertFalse(r["actual_socket_mating_verified"]);self.assertTrue(r["strict_default_gate_unchanged"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_socket_and_partition_mutants(self):
        s={(ref,str(i)):f"net{i}"for ref in("A1","J9")for i in range(1,14)}
        b={k:v for k,v in s.items()if k[0]!="A1"}
        self.assertTrue(compare(s,b)["bijective_common_partition"])
        wrong=dict(b);wrong["J9","1"]=b["J9","2"]
        with self.assertRaisesRegex(ValueError,"socket route"):compare(s,wrong)
        wrong=dict(b);wrong["A1","1"]=s["A1","1"]
        with self.assertRaisesRegex(ValueError,"outside A1"):compare(s,wrong)
