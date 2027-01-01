"""Visible numbered PIC and opamp roles, no program reconstruction."""
import json
from unittest import TestCase
from scripts.check_bmc116_visible_roles import ROOT,measure
class BMC116VisibleRolesTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc116-visible-roles-1081.json").read_text())
        self.assertEqual(r,json.loads(json.dumps(measure())))
        self.assertEqual(r["PIC_visible_pin_roles"],{"1":"v5","2":"RT","3":"MT","4":"gate_conditioned","5":"pic_output","6":"freq_adc","7":"repeat_adc","8":"gnd"})
        self.assertEqual(len(r["quad_visible_pin_roles"]),14)
        self.assertEqual((r["resistor_count_discrete"],r["bussed_100k_elements"]),(17,4))
        self.assertEqual(len(r["diode_directions"]),6)
        self.assertFalse(r["actual_firmware_config_bits_timer_ADC_and_rng_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
