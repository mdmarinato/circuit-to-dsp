"""Regression control for remote versus local output feedback topology."""
import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_buff_mult_tl074 import deck
from scripts.check_len_buff_mult_feedback import move_feedback_before_series_resistor


class LenBuffMultFeedbackTests(TestCase):
    def test_mutation_changes_only_feedback_pickup(self):
        original=deck("MODEL",(True,True),0,12)
        wrong=move_feedback_before_series_resistor(original)
        for i in range(1,7):
            source="in1" if i<=3 else "in2"
            self.assertIn(f"XU{i} {source} o{i} vplus vminus raw{i} TL074",original)
            self.assertIn(f"XU{i} {source} raw{i} vplus vminus raw{i} TL074",wrong)
            self.assertIn(f"Rseries{i} raw{i} o{i} 270",wrong)
        with self.assertRaises(ValueError):move_feedback_before_series_resistor(wrong)

    def test_measured_wrong_feedback_is_detected_at_every_output(self):
        path=Path(__file__).resolve().parents[1]/"database/source-revision-audits/len-buff-mult-feedback-191.json"
        r=json.loads(path.read_text())
        self.assertEqual(r["all_output_AC_values"],384)
        self.assertEqual(len(r["observations"]),12)
        self.assertFalse(r["DSP_qualified"])
        self.assertFalse(r["unmodified_vendor_model_qualified"])
        for o in r["observations"]:
            self.assertLess(o["delta_at_20hz_db"],-.01)
            self.assertLess(abs(o["delta_at_20hz_db"]-o["ideal_local_sense_divider_db"]),.002)
