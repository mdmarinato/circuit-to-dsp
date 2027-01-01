"""Preserve observed synthetic event collisions without claiming hardware timing."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_super_phrsr_clock_events import ROOT,reference

class SuperPHRSRClockEventsTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-phrsr-clock-events-646.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"25d468b44ac13085d5bf35ad74eedda28744fea08f0bd7e101bfbc4a579fe691")
        r=json.loads(raw)
        self.assertEqual(r["cases"],960)
        self.assertEqual(r["mismatches"],[])
        self.assertEqual(r["simultaneous_two_step_callback_cases"],60)
        self.assertEqual(r["early_clock_mutation_detected_cases"],210)
        self.assertFalse(r["hardware_state_reachability_qualified"])
        self.assertFalse(r["actual_interrupt_and_ADC_timing_qualified"])
        self.assertFalse(r["firmware_ELF_executed_or_flashed"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])

    def test_double_callback_synthetic_boundary(self):
        r=reference({"seq_phase_accumulator":1<<27,"rate_pot_val":0,
                     "last_clk_in_state":1,"mock_clock":0,"last_clk_out":1,
                     "delayed_clk":0,"mock_interrupt":1,"mock_steps":0,
                     "mock_dac_value":0,"mock_dac_writes":0})
        self.assertEqual(r["mock_steps"],2)
        self.assertEqual(r["delayed_clk"],1)
        self.assertEqual(r["mock_dac_writes"],0)
