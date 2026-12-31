"""Conditional D7 states do not certify actual diode or LED behavior."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_super_scanner_channel import ROOT,reference,deck

class SuperScannerChannelTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-scanner-channel-597.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"399c8c80b86d8c6e5d5e00faaf60dc33a1e10a87361ca84ec0d7451d2f86a1f8")
        r=json.loads(raw);self.assertEqual((r["cases"],r["passes"]),(48,24))
        self.assertEqual(sum(v["ideal_linear_interval_exceeded"]for v in r["rows"]),24)
        self.assertEqual(sum(v["pass"]and v["D7_conditional_state"]=="clamped"for v in r["rows"]),12)
        self.assertGreater(r["wrong_feedback_resistor_error_V"],3)
        self.assertFalse(r["actual_D7_D6_LED_jack_and_TL074PW_grade_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_explicit_state_oracle(self):
        self.assertEqual(reference(0,1,0),(False,(0,0,0,0)))
        self.assertTrue(reference(4,1,0)[0])
        self.assertIn("Vforced_D7 plusA next 0.65",deck("MODEL",4,1,0,10000))
        self.assertFalse(any("Vforced_D7" in x for x in deck("MODEL",0,1,0,10000)))
