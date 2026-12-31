"""Only channel A visible input unit is conditionally measured."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_super_svfs_input_inverter import ROOT,dc_deck,ac_deck

class SuperSVFsInputInverterTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-svfs-input-inverter-619.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"1d3ec0bcb3ddd7ba440fccad4daf51704ce0d1f976d2c4db6a40c30aa8137ae1")
        r=json.loads(raw);self.assertEqual((r["dc_cases"],r["dc_passes"],r["ac_cases"],r["ac_passes"]),(15,15,36,32))
        self.assertEqual({v["frequency_hz"]for v in r["ac_rows"]if not v["pass"]},{60000})
        self.assertGreater(r["wrong_feedback_error_V"],1.99)
        self.assertTrue(r["channel_B_missing_U6_BOM_not_substituted"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_original_visible_values(self):
        self.assertIn("Rnext amp nextsum 100k",dc_deck("MODEL",2,0))
        self.assertIn("Rfeedback amp summing 100000",dc_deck("MODEL",2,0))
        self.assertIn("Vnext nextsum 0 0",ac_deck("MODEL",None))
