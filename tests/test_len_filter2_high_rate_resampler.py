"""Exact actual wire control and independent impulse reference, not model signal."""
from hashlib import sha256
import json
from unittest import TestCase
import numpy as np
from scripts.check_len_filter2_high_rate_resampler import ROOT,FACTORS,wire_reference,taps,wire_harness,DELAY


class Filter2HighRateResamplerTests(TestCase):
    def test_frozen_actual_wire_controls(self):
        raw=(ROOT/"database/source-revision-audits/len-filter2-high-rate-resampler-429.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), "50606d69d556cf0c41d8f4b96918c4142777d98d2af49b4805b4bf3417d749de")
        r=json.loads(raw)
        self.assertEqual([v["factor"] for v in r["rows"]],list(FACTORS))
        for v in r["rows"]:
            self.assertEqual(v["wire_delay_samples"],DELAY)
            self.assertEqual(v["cross_lane_peak"],0)
            self.assertTrue(v["repeat_exact"])
            self.assertLessEqual(v["peak_reference_error"],1e-12)
            self.assertEqual(v["tap_sha256"],sha256(taps(v["factor"]).astype("<f8").tobytes()).hexdigest())
            self.assertEqual(v["identity"]["harness_sha256"],sha256(wire_harness(v["factor"]).encode()).hexdigest())
        for flag in ("model_signal_qualified","real_time_qualified","whole_circuit_DSP_qualified"):
            self.assertFalse(r[flag])

    def test_direct_impulse_phase_and_refuse_unreviewed_factor(self):
        for factor in FACTORS:
            self.assertEqual(np.argmax(abs(wire_reference(factor))),DELAY)
        with self.assertRaises(ValueError):taps(16)
