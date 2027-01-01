"""Original BOM/placement/outline membership never implies continuity."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_super_chorus_manufacturing import ROOT

class SuperChorusManufacturingTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-chorus-manufacturing-800.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"713da8355faae683982be3d557e518ed569a148bcc7a1af490df3c75007f4c8a")
        r=json.loads(raw)
        self.assertEqual((r["bom_designators"],r["placement_designators"],r["common"]),(66,66,66))
        self.assertEqual(r["placement_by_side"],{"Bottom":55,"Top":11})
        self.assertEqual(r["outside_outline"],[])
        self.assertEqual(len(r["main_archive_entries"]),10)
        self.assertEqual([x["control"]for x in r["negative_controls"]],["renamed_placement","duplicate_placement","outside_outline"])
        self.assertFalse(r["native_pin_or_copper_correspondence_qualified"])
        self.assertFalse(r["same_actual_manufacturing_batch_qualified"])
