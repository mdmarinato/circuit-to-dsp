"""Actual delayed compare callback attribution and deadline refusal."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_envelope2_avr_deadline import ROOT, BASE_TRACE, ELF_SHA


class LenEnvelope2AVRDeadlineTests(TestCase):
    def test_exact_observed_deadline_refusal(self):
        raw=(ROOT/"database/source-revision-audits/len-envelope2-avr-deadline-504.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"bb9387e4a348a778010ed00e6b6d43aa704bcdd1401dfb3b13e4f54cae8ec367")
        r=json.loads(raw);o=r["observations"]
        self.assertEqual(r["exact_ELF_sha256"],ELF_SHA)
        self.assertEqual(r["filtered_trace_sha256"],BASE_TRACE)
        self.assertTrue(r["repeat_exact"])
        self.assertEqual((o["timer_pending_callbacks"],o["timer_started_callbacks"],o["timer_ended_callbacks"]),(4991,4991,4991))
        self.assertEqual(o["nonzero_pending_to_ISR_entry_delays"],208)
        self.assertEqual(o["pending_to_ISR_entry_cycles_min_max"],[0,110])
        self.assertEqual(o["timer_ISR_duration_over_800_cycles"],1)
        self.assertEqual(o["timer_pending_during_prior_timer_ISR"],[{"frame":2506,"pending_cycle":2012362,"prior_timer_entry":2011563,
                    "prior_timer_exit":2012431,"prior_duration":868,"next_timer_entry":2012437,"delay_cycles":75}])
        self.assertEqual([v["delay_cycles"] for v in o["timer_pending_during_gate_ISR"]],[110,97])
        self.assertFalse(r["all_deadlines_qualified"])
        self.assertFalse(r["hardware_missed_interrupts_verified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        self.assertEqual(r["physical_fidelity"],"not_run")
