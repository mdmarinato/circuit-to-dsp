import json
from pathlib import Path
from unittest import TestCase
import numpy as np
from scripts.check_len_mixer2_output_feedback import feedback

ROOT = Path(__file__).resolve().parents[1]
RECEIPTS = ROOT / "database/source-revision-audits"


class Mixer2OutputFeedbackTests(TestCase):
    def test_causal_prefix_reset_independence_and_exact_binary32(self):
        x = np.zeros((3, 128, 2))
        x[0, :, 0] = np.linspace(.123456789, .000112233, 128)
        x[1, :, 1] = np.linspace(-.123456789, .000112233, 128)
        a, residual = feedback(x)
        np.testing.assert_array_equal(a, a.astype(np.float32).astype(float))
        np.testing.assert_array_equal(feedback(x[:, :64, :])[0], a[:, :64, :])
        np.testing.assert_array_equal(feedback(x)[0], a)
        np.testing.assert_array_equal(a[0,:,1], 0.)
        np.testing.assert_array_equal(a[1,:,0], 0.)
        np.testing.assert_array_equal(a[2], 0.)
        prior = np.concatenate([np.zeros_like(residual[:, :1]), residual[:, :-1]], axis=1)
        np.testing.assert_allclose(a-x, prior-residual, atol=1e-16, rtol=0.)

    def test_same_nearest_controls_and_separate_feedback_verdicts(self):
        r = json.loads((RECEIPTS / "len-mixer2-output-feedback-275.json").read_text())
        floor = json.loads((RECEIPTS / "len-mixer2-output-floor-274.json").read_text())
        self.assertEqual(len(r["hosts"]), 8)
        self.assertEqual(len(r["observations"]), 672)
        for a, b in zip(floor["observations"], r["observations"]):
            for key in ("rail_v", "pot_resistance_fractions", "output1_patched", "driver", "port", "active", "hz"):
                self.assertEqual(a[key], b[key])
            for name in ("wide_float_literals", "wide_decimal_literals"):
                self.assertEqual(a[name+"_rounded"], b[name+"_nearest"])
                self.assertTrue(b[name+"_feedback"]["pass"])
        for h in r["hosts"]:
            for v in h["feedback"].values():
                self.assertTrue(v["reset_exact"])
                self.assertLessEqual(v["max_telescoping_sample_error_v"], 1e-15)
        self.assertFalse(r["refit"])
        self.assertFalse(r["causal_host_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
