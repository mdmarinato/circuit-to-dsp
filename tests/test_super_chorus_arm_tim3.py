"""Archived control interrupt gate and synthetic ADC/PWM register boundary."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_super_chorus_arm_tim3 import ROOT,expected_params,TIM1,TIM3
class SuperChorusARMTIM3Tests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-chorus-arm-tim3-817.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"9e0b131e7c6f4713ecc899a49c35e3d14dfab79c39ec46c97c2e49c215fb52e2")
        r=json.loads(raw)
        self.assertEqual((r["cases"],r["exact_control_matches"],r["active_handler_cases"],r["inactive_handler_cases"]),(80,80,20,60))
        self.assertEqual(r["CCR1_writes_above_authored_TIM1_ARR_4096"],5)
        for x in r["rows"]:
            self.assertTrue(x["exact_control_match"])
            if x["control_called"]:
                self.assertEqual(x["captured_params"],[list(expected_params(x["raw_ADC_snapshot"]))])
                self.assertEqual(x["synthetic_register_writes"][0],[TIM3+16,0xfffffffe])
                self.assertEqual(x["synthetic_register_writes"][1][0],TIM1+52)
            else:self.assertEqual(x["synthetic_register_writes"],[])
        self.assertTrue(r["synthetic_only_no_actual_TIM_SR_clear_or_PWM_semantics_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
