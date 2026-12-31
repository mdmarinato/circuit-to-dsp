"""Manufacturing identities and bounds are not pin-net/copper certification."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_super_scanner_manufacturing import ROOT

class SuperScannerManufacturingTest(TestCase):
    def test_frozen_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-scanner-manufacturing-593.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"25ad375bfda4199689ce92e06726c43b6d5ed95d2e3f91682486f08d5a7ee2f4")
        r=json.loads(raw)
        self.assertEqual((r["bom_designators"],r["placement_designators"],r["common"]),(98,98,98))
        self.assertEqual(r["groups"],{"root":26,"1":18,"2":18,"3":18,"4":18})
        self.assertEqual(r["placement_by_side"],{"Bottom":86,"Top":12})
        self.assertEqual(r["outside_outline"],[])
        self.assertEqual(len(r["main_archive_entries"]),14)
        self.assertEqual(len(r["drill_tool_diameters_inch"]),7)
        self.assertEqual(len(r["negative_controls"]),2)
        self.assertFalse(r["native_pin_or_copper_correspondence_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
