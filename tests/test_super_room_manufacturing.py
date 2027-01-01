"""Placement and outline equality do not prove same board or electrical nets."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_super_room_manufacturing import ROOT
class SuperRoomManufacturingTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-room-manufacturing-819.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"0835b30f67fcfcbf7017e455333a38eda1b5100ed888122774418be2692d80f2")
        r=json.loads(raw)
        self.assertEqual((r["bom_designators"],r["placement_designators"],r["common"]),(52,52,52))
        self.assertEqual(r["placement_by_side"],{"Bottom":44,"Top":8})
        self.assertEqual(r["outside_outline"],[])
        self.assertEqual(r["native_Gerber_outline_filename"],"plate_REV1.GKO")
        self.assertTrue(r["outer_archive_ROOM_Rev1_internal_plate_Rev1_label_mismatch"])
        self.assertFalse(r["same_actual_manufacturing_batch_qualified"])
        self.assertFalse(r["native_pin_or_copper_correspondence_qualified"])
