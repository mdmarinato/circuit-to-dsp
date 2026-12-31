"""Placement identity and outer geometry do not qualify population or panel revisions."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_super_phrsr_manufacturing import ROOT

class SuperPHRSRManufacturingTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-phrsr-manufacturing-639.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"9d9374bbc41c2deb428ee6fd1bd97ed0bca4e34652b718234a263a6d293177f9")
        r=json.loads(raw)
        self.assertEqual((r["bom_designators"],r["placement_designators"],r["common"]),(58,58,58))
        self.assertEqual(r["placement_by_side"],{"Bottom":46,"Top":12})
        self.assertEqual(r["outside_outline"],[])
        self.assertEqual(r["C8_BOM_population"],"DNP")
        self.assertTrue(r["C8_placement_identity_present"])
        self.assertTrue(r["panel_outer_rectangles_match"])
        self.assertEqual(sorted(len(p["entries"])for p in r["panels"].values()),[9,11])
        self.assertFalse(r["panel_same_manufacturing_revision_qualified"])
        self.assertEqual(len(r["negative_controls"]),2)
        self.assertFalse(r["native_pin_or_copper_correspondence_qualified"])
