"""Visual review never fills unshown connector pins or jack state."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_super_scanner_visual_ledger import ROOT,ROOT_PINS,CHANNEL_PINS,J2_VISIBLE,HIERARCHY

class SuperScannerVisualTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-scanner-visual-ledger-594.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"ef7472ac5907ab9dba23cd59e3169d3009162ea3234c32764fabb0b3c9ea3e05")
        r=json.loads(raw);self.assertEqual((r["root_components"],r["template_components"],r["BOM_expanded_components"]),(26,18,98))
        self.assertEqual(r["visual_numbered_contacts_including_NC"],261)
        self.assertEqual(r["connector_J2_even_pins_not_inferred"],[2,4,6,8,10])
        self.assertTrue(r["wrong_BOM_resistor_refused"]);self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_literal_routes(self):
        self.assertEqual(ROOT_PINS["R1"],("minusB","cv1_wiper","minusA"))
        self.assertEqual(CHANNEL_PINS["R24"],("GND","jack_normal"))
        self.assertEqual(CHANNEL_PINS["D6"][0],"jack_tip")
        self.assertEqual(HIERARCHY[-1]["LAST"],"GND")
        for a,b in zip(HIERARCHY,HIERARCHY[1:]):self.assertEqual(a["LAST"],b["NEXT"])
        self.assertNotIn("2",J2_VISIBLE)
