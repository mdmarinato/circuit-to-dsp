"""An unplugged/normal return is not a permanent tip resistor."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_super_scanner_jack_boundary import ROOT,reference,deck

class SuperScannerJackBoundaryTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-scanner-jack-601.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"3c6a5201f8c743f0fb8a0881f7a10c75352931d91b2f92a4c09cecf414fa5dc6")
        r=json.loads(raw);self.assertEqual((r["cases"],r["measured_cases"],r["passes"]),(40,35,35))
        self.assertEqual(len(r["unanchored_refusals"]),5)
        self.assertTrue(all(not x["normal_closed"]and x["external_load_ohm"]is None for x in r["unanchored_refusals"]))
        self.assertGreater(r["wrong_always_connected_R24_error_V"],.009)
        self.assertFalse(r["actual_D6_LEDs_TL074_input_bias_and_physical_jack_state_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_explicit_anchoring(self):
        self.assertIsNone(reference(5,False,None))
        with self.assertRaises(ValueError):deck(5,False,None)
        self.assertIn("Vnormal tip jack_normal 0",deck(5,True,None))
        self.assertNotIn("Vnormal tip jack_normal 0",deck(5,False,100000))
