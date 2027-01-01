"""Do not infer physical remap from matching orderables."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_super_vcas_parts import ROOT, compare

class SuperVCAsPartsTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-vcas-parts-633.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"b4b18ae49c6fdab78165d8db39b48eb45d96854ce978a59d2a3313e36e49639e")
        r=json.loads(raw)
        self.assertEqual(len(r["source_BOM_orderables"]),20)
        self.assertEqual(len(r["author_archived_documents"]),3)
        self.assertEqual(r["slider"]["nominal_ohm"],10000)
        self.assertEqual(r["slider"]["standard_tolerance_fraction"],.2)
        self.assertIsNone(r["slider"]["actual_end_resistance_and_orientation"])
        self.assertEqual(r["rotary"]["nominal_BOM_ohm"],10000)
        self.assertIsNone(r["rotary"]["archived_electrical_taper_and_tolerance"])
        self.assertTrue(r["jack"]["same_number_mapping_conflicts"])
        self.assertIsNone(r["jack"]["native_footprint_remap"])
        self.assertFalse(r["installed_part_and_native_footprint_qualified"])
        self.assertEqual(len(r["negative_controls"]),3)

    def test_no_incomplete_BOM(self):
        with self.assertRaises(ValueError):
            compare(b"Comment,Designator\nPTA2043-2015DPB103,U4_1\n")
