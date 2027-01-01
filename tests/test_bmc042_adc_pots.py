"""Conditional attack/decay pot filters and explicit ADC assumptions."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc042_adc_pots import ROOT,reference,LIMIT

class BMC042AdcPotsTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc042-adc-pots-873.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"0cf3346aa0df44b174f6928124cc988c0d6656bd98b1f71611d033f836727975")
        r=json.loads(raw)
        self.assertEqual((r["passes"],len(r["rows"])),(525,525))
        self.assertLessEqual(max(q["max_error"]for q in r["rows"]),LIMIT)
        self.assertGreater(r["wrong_ADC_cap_error"],.34)
        self.assertTrue(r["schematic_capacitor_values_not_installed_BOM_resolution"])
        self.assertFalse(r["actual_ADC_sampling_or_input_load_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_end_positions(self):
        self.assertEqual(reference(0.,1.,(1e6,1e6),100),[0j,1+0j])
