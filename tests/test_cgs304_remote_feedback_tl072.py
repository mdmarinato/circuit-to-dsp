"""Conditional family-model refusals preserve the mathematical rail guard."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_cgs304_remote_feedback_tl072 import ROOT

class CGS304RemoteFeedbackTL072Test(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/cgs304-remote-feedback-tl072-652.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"47b654b0e9b3755128ba09497d585d3ba97e5743154c8077a60555f44eeb7ec7")
        r=json.loads(raw)
        self.assertEqual((r["dc_cases"],r["dc_passes"],r["ac_cases"],r["ac_passes"]),(25,21,45,37))
        self.assertEqual(r["prior_rail_guard_refusals_preserved"],2)
        self.assertEqual({v["hypothetical_load_ohm"]for v in r["dc_rows"]if not v["pass"]},{100.})
        self.assertEqual(len([v for v in r["ac_rows"]if not v["pass"]]),8)
        self.assertGreater(r["wrong_feedback_before_series_delta_V_per_V"],.1)
        self.assertFalse(r["actual_TL072_grade_output_current_limit_and_stability_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
