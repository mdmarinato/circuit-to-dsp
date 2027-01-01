"""Conditional forced LED current and external load scope."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc042_led_load import ROOT,reference,LIMIT

class BMC042LedLoadTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc042-led-load-876.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"f131c56a84d3e2d6d247c74d8879fa75656736f55bf89b87d8b027b200fc16fd")
        r=json.loads(raw)
        self.assertEqual((r["passes"],len(r["rows"])),(45,45))
        self.assertLessEqual(max(q["max_error"]for q in r["rows"]),LIMIT)
        self.assertAlmostEqual(r["max_imposed_total_output_current_a"],.006)
        self.assertAlmostEqual(r["wrong_LED_resistor_current_error_a"],.027)
        self.assertFalse(r["actual_LED_forward_voltage_TL072_compliance_or_current_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_forced_led_open(self):
        self.assertEqual(reference(.5,2.,10000.)[1],0.)
