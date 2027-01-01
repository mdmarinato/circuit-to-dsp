"""Original PWM RC and buffer transfer under explicit source conditions."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc042_pwm_ac import ROOT,reference,LIMIT

class BMC042PwmAcTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc042-pwm-ac-871.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"f0105539371d5762ba69cc35ad5d791c419b1c0df0facd4990756e7820936c48")
        r=json.loads(raw)
        self.assertEqual((r["passes"],len(r["rows"])),(81,81))
        self.assertLessEqual(max(q["max_error"]for q in r["rows"]),LIMIT)
        self.assertAlmostEqual(r["ideal_time_constant_s"],.0033)
        self.assertAlmostEqual(r["ideal_unloaded_corner_hz"],48.2287706339)
        self.assertGreater(r["wrong_Rfilter_error"],.7)
        self.assertFalse(r["actual_PWM_rate_source_impedance_and_LED_loading_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_corner(self):
        self.assertLess(abs(reference(0.,10000.,1000)[0]),abs(reference(0.,10000.,1)[0]))
