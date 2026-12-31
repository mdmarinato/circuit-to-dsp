"""Exact manufacturing names and identities are not proof of revision equivalence."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_super_vcas_manufacturing import ROOT,OUTLINE

class SuperVCAsManufacturingTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-vcas-manufacturing-629.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"557b5a1cc80eb6417f38878204e98ca0a4cdc595dc0f6db23b5f395b11e7b493")
        r=json.loads(raw);self.assertEqual((r["bom_designators"],r["placement_designators"],r["common"]),(157,157,157))
        self.assertEqual(r["groups"],{"root":27,"1":65,"2":65})
        self.assertEqual(r["placement_by_side"],{"Bottom":133,"Top":24})
        self.assertEqual(r["outside_outline"],[]);self.assertEqual(r["native_Gerber_outline_filename"],OUTLINE)
        self.assertEqual(len(r["drill_tool_diameters_inch"]),10)
        self.assertEqual(len(r["negative_controls"]),2)
        self.assertFalse(r["same_actual_manufacturing_revision_qualified"])
        self.assertFalse(r["native_pin_or_copper_correspondence_qualified"])
