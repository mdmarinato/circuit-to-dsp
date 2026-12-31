"""Conditional acquisition remains isolated from gate driver and hold leakage."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_noise_sh_j309_acquire import ROOT,stimulus,deck

class LenNoiseSHAcquireTest(TestCase):
    def test_exact_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-noise-sh-j309-acquire-544.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"0a307c93790209344001e30a204b34d345e736c97799adcac1f8297f2bd023eb")
        r=json.loads(raw);self.assertEqual((r["observations"],r["passes"]),(72,72))
        self.assertEqual(r["hold_C_F"],1e-8);self.assertEqual(r["forced_gate_relative_to_source_V"],0)
        self.assertLess(max(x["absolute_error_V"]for x in r["rows"]),1.8e-5)
        self.assertGreater(r["wrong_C15_times_two_max_error_V"],.02)
        self.assertTrue(r["omitted_original_gate_diode_bias_network"])
        self.assertFalse(r["actual_trigger_and_hold_leakage_qualified"]);self.assertFalse(r["actual_downstream_TL074_loading_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_stimulus_and_cap_control(self):
        self.assertAlmostEqual(stimulus(1.5e-6,.1),.05)
        self.assertEqual(stimulus(.5e-6,-.1),-0.)
        self.assertEqual(stimulus(3e-6,-.1),-.1)
        a=deck("J",{"VTO":"-2"},.1)
        self.assertEqual(a.replace("C15 hold 0 1e-08","C15 hold 0 2e-08"),deck("J",{"VTO":"-2"},.1,True))
