"""Source-extracted step routine with mocked DAC and explicit synthetic boundaries."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_super_phrsr_step_state import ROOT,reference

class SuperPHRSRStepStateTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-phrsr-step-state-645.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"c0d31a8123508ab82ea3b8a188b924239d9d0235bddd6cc1cf6e422281f01752")
        r=json.loads(raw)
        self.assertEqual(r["state_comparisons"],2048)
        self.assertEqual(r["mismatches"],[])
        self.assertEqual(r["mutant_detected_observations"],{"wrong_DAC_sequence":1931,"wrong_ring_mask":1489})
        self.assertFalse(r["actual_hardware_reachability_qualified"])
        self.assertFalse(r["actual_TIM3_ISR_and_ADC_timing_qualified"])
        self.assertFalse(r["firmware_ELF_executed_or_flashed"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])

    def test_ring_and_DAC_order(self):
        s={"seq_index":65535,"DC_pot_val":1234}
        for lane,button in (("a","left_button_state"),("b","right_button_state")):
            p="seq_"+lane+"_"
            s.update({p+"index":15,p+"start":0,p+"count":15,p+"length":16,
                      "steps_"+lane+"_flag":0,button:0 if lane=="a"else 1,
                      "seq_"+lane:[0]*16})
        r=reference(s)
        self.assertEqual((r["seq_index"],r["seq_a_index"],r["seq_b_index"]),(0,0,0))
        self.assertEqual((r["dac_ch1"],r["dac_ch2"]),(0,1234))
