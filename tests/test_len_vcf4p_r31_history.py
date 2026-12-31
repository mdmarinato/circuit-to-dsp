"""Exact documented R31 change with paired isolated conditional comparator."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_vcf4p_r31_history import ROOT,CHANGE,PARENT,REVISION,OLD


class LenVCF4PR31HistoryTests(TestCase):
    def test_historical_R31_change_and_paired_controls(self):
        raw=(ROOT/"database/source-revision-audits/len-vcf4p-r31-history-532.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"8fc1a806c96a4a800792322729fd354c444dcc3562f28fddda725921f2b5e3eb")
        r=json.loads(raw)
        self.assertEqual((r["author_change"],r["parent"],r["pinned_revision"]),(CHANGE,PARENT,REVISION))
        self.assertTrue(r["pinned_ancestor_verified"])
        self.assertEqual(r["historical_exact_assets"],{k:list(v)for k,v in OLD.items()})
        for k in ("schematic_value","BOM_value","PCB_value"):
            self.assertEqual(r["historical_source_R31"][k],"47K")
            self.assertEqual(r["current_source_R31"][k],"33K")
        self.assertEqual((r["historical_linear_passes"],r["current_eligible"],r["historical_eligible"]),(24,12,12))
        lo,hi=r["expo_magnitude_ratio_min_max"]
        self.assertGreater(lo,1.32);self.assertLess(hi,1.40)
        self.assertTrue(r["same_current_source_control_deck_except_R31"])
        self.assertTrue(r["not_full_historical_board_reconstruction"])
        self.assertFalse(r["actual_octave_tracking_measured"])
        self.assertTrue(r["original_input_bias_refusal_unchanged"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
