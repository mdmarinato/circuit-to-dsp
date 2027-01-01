"""Generic red LED pair law is explicit, never the installed LED curve."""
import json
from unittest import TestCase
from scripts.check_bmc115_led_feedback import ROOT,reference
class BMC115LEDFeedbackTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc115-led-feedback-1069.json").read_text())
        self.assertEqual((len(r["rows"]),r["passes"],r["conducting_cases"]),(90,90,36))
        for q in r["rows"]:
            w=reference(q["switch_route"],q["forced_drives_v"],q["electrical_fractions"],q["generic_per_LED_forward_v"],q["generic_pair_series_ohm"])
            self.assertLessEqual(max(abs(a-b)for a,b in zip(w,q["actual_v"])),r["limit_v"])
            self.assertEqual(q["feedback_pair_conducting"],abs(w[-1])>2*q["generic_per_LED_forward_v"])
        self.assertFalse(r["actual_LED_current_law_and_opamp_recovery_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
