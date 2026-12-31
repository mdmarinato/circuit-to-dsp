"""Exact disjoint AVR holdout and retained deadline refusal."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_envelope2_avr_holdout import ROOT, ELF_SHA, LIB_SHA, MV, DRIVES


class LenEnvelope2AVRHoldoutTests(TestCase):
    def test_complete_release_observation(self):
        raw=(ROOT/"database/source-revision-audits/len-envelope2-avr-holdout-503.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"d3afc4d0eb23419dcaee46c93c1ee1573fa6aec9b511f8ce461b437d26e072c8")
        r=json.loads(raw);o=r["observed"]
        self.assertEqual(r["exact_ELF_sha256"],ELF_SHA)
        self.assertEqual(r["simavr_library_sha256"],LIB_SHA)
        self.assertEqual(r["harness_source_sha256"],sha256((ROOT/"scripts/len_envelope2_avr_holdout_probe.c").read_bytes()).hexdigest())
        self.assertEqual(r["stimulus_mV"],MV)
        self.assertEqual(r["scheduled_gates"],[list(x) for x in DRIVES])
        self.assertEqual((o["completed_frames"],o["exact_lane_comparisons"],o["mismatched_frames"]),(4991,9982,0))
        self.assertIsNone(o["trailing_bounded_frame"])
        self.assertEqual((o["active_frames"],o["swapped_lane_differences"],o["one_frame_shift_differences"]),(640,640,308))
        for x in o["final_state"]:
            self.assertEqual((x["AVR_state"],x["AVR_output"],x["reference_state"],x["reference_output"]),(0,0,"off",0))
        self.assertEqual(o["timer_ISR_duration_cycles_min_max"],[260,868])
        self.assertTrue(r["ISR_duration_exceeds_nominal_period"])
        self.assertTrue(r["repeat_exact"])
        self.assertFalse(r["all_deadlines_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        self.assertEqual(r["physical_fidelity"],"not_run")
