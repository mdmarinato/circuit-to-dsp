"""Exact v1 common partition distinct from actual external board assembly."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_wavefolder_v1_board import ROOT,compare

class LenWavefolderV1BoardTest(TestCase):
    def test_exact_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-wavefolder-v1-board-580.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"62205bd3638d169fe8b184dba32ed9cf53d51da4255dccbb324b1f4aae7b1c38")
        r=json.loads(raw);o=r["comparison"]
        self.assertEqual((o["common_contacts"],o["partition_count"],o["literal_label_matches"]),(206,77,90))
        self.assertTrue(o["bijective_common_partition"]);self.assertEqual(r["source_excluded_refs"],["H1"])
        self.assertEqual(r["anonymous_plated_pads_by_ref"],{"RV6":2,"RV8":2})
        self.assertTrue(all(x["refused"]for x in r["negative_controls"]))
        self.assertFalse(r["target_actual_external_mating_verified"]);self.assertTrue(r["strict_default_gate_unchanged"])
    def test_partition_split(self):
        s={("A","1"):"a",("B","1"):"a",("A","2"):"b",("B","2"):"b"}
        b={("A","1"):"x",("B","1"):"x",("A","2"):"y",("B","2"):"y"}
        self.assertTrue(compare(s,b)["bijective_common_partition"])
        b["B","1"]="y"
        with self.assertRaises(ValueError):compare(s,b)
