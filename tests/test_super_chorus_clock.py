"""Preserve nominal register arithmetic and explicit source-rate disagreements."""
import json
from fractions import Fraction
from hashlib import sha256
from unittest import TestCase
from scripts.check_super_chorus_clock import ROOT

class SuperChorusClockTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-chorus-clock-801.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"a8a3dcec5f1e16e1cff4a90a02a5570fc4a402c582d5bf1f8acd597650dda02a")
        r=json.loads(raw)
        self.assertEqual(Fraction(r["nominal_APB1_timer_clock_hz"]),48000000)
        for name,n in (("2",961),("3",6401)):
            t=r["timers"][name]
            self.assertEqual(t["nominal_ticks_per_event"],n)
            self.assertEqual(Fraction(t["nominal_event_rate_hz"]),Fraction(48000000,n))
        self.assertEqual((r["filter_source_sample_rate_hz"],r["smoothing_source_sample_rate_hz"]),(53333,53000))
        self.assertAlmostEqual(r["conditional_buffer_duration_s"],.3003125)
        self.assertAlmostEqual(r["conditional_LFO_frequency_ratio_vs_parameter"],.4994796858431769)
        self.assertFalse(r["source_sample_rate_matches_nominal_timer"])
        self.assertTrue(r["mutated_timer_refused"])
        self.assertFalse(r["physical_clock_and_irq_latency_measured"])
