"""Placement-guide metadata is independent evidence, never a repair."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_noise_sh_board_partition import ROOT,atom,compare,endpoint_path

class LenNoiseSHBoardPartitionTest(TestCase):
    def test_exact_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-noise-sh-board-partition-536.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"a1ceac084d141e1b65441e23590ecd0c621949e1df9e013ff8fb96da946a5c14")
        r=json.loads(raw);c=r["comparison"]
        self.assertEqual((c["common_numbered_contacts"],c["source_partition_count"],c["board_partition_count"],c["bijective_partition_count"]),(234,78,78,75))
        self.assertFalse(c["bijective"])
        self.assertEqual([(x["header_pin"],x["source_jack_tip"],x["header_board_net"])for x in r["literal_endpoint_route_witnesses"]],
                         [("10","J8","Net-(J6-PadT)"),("15","J6","Net-(J7-PadT)"),("20","J7","Net-(J8-PadT)")])
        self.assertEqual(r["BOM_identity"]["BOM_missing_source_refs"],["J10","J11","J9"])
        self.assertEqual(r["BOM_identity"]["placement_guide_missing_source_refs"],["H1"])
        self.assertFalse(r["whole_circuit_DSP_qualified"]);self.assertTrue(r["placement_guide_not_fabrication_source"])
    def test_split_and_merge_detection(self):
        part=lambda *keys:{"pins":[{"reference":r,"pin":p}for r,p in keys]}
        groups=[part(("J1","1"),("J2","1")),part(("J1","2"),("J2","2"))]
        nets={1:"a",2:"b"}
        correct={("J1","1"):1,("J2","1"):1,("J1","2"):2,("J2","2"):2}
        self.assertTrue(compare(groups,correct,nets)["bijective"])
        wrong=dict(correct);wrong[("J2","1")]=2;wrong[("J2","2")]=1
        r=compare(groups,wrong,nets);self.assertFalse(r["bijective"]);self.assertEqual(r["bijective_partition_count"],0)
        del wrong[("J2","1")]
        with self.assertRaisesRegex(ValueError,"Missing or extra"):compare(groups,wrong,nets)
    def test_route_witness_requires_literal_segments(self):
        w=[(0,0,2,0),(2,0,2,4),(2,4,4,4)]
        self.assertEqual(endpoint_path(w,(0,0),(4,4)),[[0,0],[2,0],[2,4],[4,4]])
        with self.assertRaises(ValueError):endpoint_path(w[:-1],(0,0),(4,4))
        self.assertEqual(atom("GND"),"GND");self.assertEqual(atom('"Net-(J5-PadT)"'),"Net-(J5-PadT)")
        with self.assertRaises(ValueError):atom("bad atom")
