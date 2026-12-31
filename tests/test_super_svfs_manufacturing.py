"""Original SVFs manufacturing references and geometric bounds only."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_super_svfs_manufacturing import ROOT,OUTLINE

class SuperSVFsManufacturingTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-svfs-manufacturing-604.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"366ebe15a2a58afa61240d2102f4283ef2e2c5d430b5cb44b9f8fda391d67f7e")
        r=json.loads(raw)
        self.assertEqual((r["bom_designators"],r["placement_designators"],r["common"]),(111,111,111))
        self.assertEqual(r["placement_by_side"],{"Bottom":91,"Top":20})
        self.assertEqual(r["outside_outline"],[])
        self.assertEqual(r["native_Gerber_outline_filename"],OUTLINE)
        self.assertEqual(len(r["main_archive_entries"]),12)
        self.assertEqual(len(r["drill_tool_diameters_inch"]),7)
        self.assertEqual(len(r["negative_controls"]),2)
        self.assertFalse(r["native_pin_or_copper_correspondence_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
