"""Forced control reference and electrical pot loading, not effect-mode mapping."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_len_fx_controls import ROOT,reference,deck

class LenFXControlsTest(TestCase):
    def test_exact_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-fx-controls-560.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"12558255de55af7528c78bc7cdbd0f8cd132b75114b0bdb7f91b6e33a32d79a9")
        r=json.loads(raw);self.assertEqual((r["cases"],r["observations"],r["passes"]),(48,240,48))
        self.assertLess(max(x["max_absolute_error"]for x in r["rows"]),1e-15)
        self.assertGreater(r["incorrect_R1_value_max_difference"],1.4)
        for flag in ("actual_ABE_VPOT_voltage_qualified","actual_ABE_control_input_loading_qualified","actual_effect_mode_thresholds_qualified","actual_pot_angle_and_switch_transition_qualified","whole_circuit_DSP_qualified"):
            self.assertFalse(r[flag])
    def test_loaded_endpoints_and_mode_separation(self):
        a=reference(3,100000,"R1",(0,.5,1));b=reference(3,100000,"R2",(0,.5,1))
        self.assertEqual(a[1],0);self.assertEqual(a[3],3)
        self.assertLess(a[2],1.5);self.assertGreater(a[0],b[0])
        self.assertIn("Vbottom2 ctl2 0 0",deck(3,100000,"R1",(0,.5,1)))
        self.assertIn("Vtop4 vpot ctl4 0",deck(3,100000,"R1",(0,.5,1)))
