"""Exact active AVR receipt and explicit incomplete frame boundary."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_envelope2_avr_active import ROOT, ELF_SHA, LIB_SHA


class LenEnvelope2AVRActiveTests(TestCase):
    def test_active_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-envelope2-avr-active-502.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"4e53f813c6871086ac2e01d594feded9558b6d85b60c67ece12e79b6a0ce5e2f")
        r=json.loads(raw)
        self.assertEqual(r["exact_ELF_sha256"],ELF_SHA)
        self.assertEqual(r["simavr_library_sha256"],LIB_SHA)
        self.assertEqual(r["harness_source_sha256"],sha256((ROOT/"scripts/len_envelope2_avr_active_probe.c").read_bytes()).hexdigest())
        self.assertTrue(r["repeat_exact"])
        o=r["observed"]
        self.assertEqual((o["completed_frames"],o["exact_lane_comparisons"],o["mismatched_frames"]),(4990,9980,0))
        self.assertEqual((o["active_frames"],o["swapped_lane_differences"],o["one_frame_shift_differences"]),(2498,2498,1145))
        self.assertEqual(o["actual_timer_start_events"],4991)
        self.assertEqual(o["timer_ISR_start_interval_cycles_min_max"],[590,1221])
        self.assertEqual(o["timer_ISR_duration_cycles_min_max"],[260,754])
        self.assertEqual(o["actual_GATE_drive_to_ISR_entry_cycles"],[2,191,4,494,2,379])
        self.assertFalse(o["trailing_bounded_frame"]["ISR_completed"])
        self.assertEqual(o["trailing_bounded_frame"]["SPI_words"],o["trailing_bounded_frame"]["reference_words"])
        self.assertEqual(o["ADC_register_observations"],32)
        self.assertFalse(r["physical_SCK_edges_measured"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        self.assertEqual(r["physical_fidelity"],"not_run")
