"""Joined filter receipt retains candidate absolute-voltage refusals."""
import json
from unittest import TestCase
from scripts.check_bmc117_joined_filter_transient import ROOT,reference,stimulus,CAP
class BMC117JoinedFilterTransientTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc117-joined-filter-transient-1105.json").read_text())
        self.assertEqual((len(r["rows"]),r["passes"],r["frames_per_case"]),(8,8,512))
        self.assertTrue(all(q["max_error_v"]<=r["limit_v"]for q in r["rows"]))
        self.assertTrue(all(q["nominal_range_refusal_samples"]>=q["candidate_abs_rating_refusal_samples"]for q in r["rows"]))
        self.assertEqual(sum(q["candidate_abs_rating_refusal_samples"]for q in r["rows"]),490)
        self.assertFalse(r["actual_TL074_fitted_diode_ADC_schedule_and_pitch_law_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_zero_state(self):
        self.assertEqual(CAP,1e-8)
        a=reference(stimulus(0.,32),.2,20.)
        self.assertEqual(float(abs(a).max()),0.)
