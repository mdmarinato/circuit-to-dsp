import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_mixer2_compiled_feedback import compiled_capture
from scripts.check_len_mixer2_output_feedback import feedback
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
RECEIPTS = ROOT / "database/source-revision-audits"


class Mixer2CompiledFeedbackTests(TestCase):
    def test_actual_compiled_scalar_state_matches_reference(self):
        source = """fun route(x0:real,x1:real,x2:real,x3:real,x4:real,x5:real) {
          mem a; val y = 0.123456789012 * x0 + a; a = 0.9 * y;
          return (y, x5); }
        fun process(x:real):real { val (a,b)=route(x,0.,0.,0.,0.,0.); return a; }
        fun noteOn(note:int, velocity:int, channel:int) {}
        fun noteOff(note:int, channel:int) {}
        fun controlChange(control:int, value:int, channel:int) {}"""
        results, _ = compiled_capture(source, n=32)
        for wide, out, residual in results.values():
            expected, expected_residual = feedback(wide)
            np.testing.assert_array_equal(out, expected)
            np.testing.assert_array_equal(residual, expected_residual)

    def test_all_original_feedback_diagnostic_bits_and_verdicts(self):
        r = json.loads((RECEIPTS / "len-mixer2-compiled-feedback-276.json").read_text())
        prior = json.loads((RECEIPTS / "len-mixer2-output-feedback-275.json").read_text())
        self.assertEqual(len(r["hosts"]), 8)
        self.assertEqual(len(r["observations"]), 672)
        for a,b in zip(prior["hosts"],r["hosts"]):
            self.assertEqual(a["source_sha256"],b["source_sha256"])
            self.assertEqual(a["generated_sha256"],b["generated_sha256"])
            self.assertTrue(all(all(v.values()) for v in b["identical"].values()))
        for a,b in zip(prior["observations"],r["observations"]):
            for key in ("rail_v","pot_resistance_fractions","output1_patched","driver","port","active","hz"):
                self.assertEqual(a[key],b[key])
            for name in ("wide_float_literals","wide_decimal_literals"):
                self.assertEqual(a[name+"_feedback"],b[name])
                self.assertTrue(b[name]["pass"])
        self.assertFalse(r["refit"])
        self.assertFalse(r["oversampled_host_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
