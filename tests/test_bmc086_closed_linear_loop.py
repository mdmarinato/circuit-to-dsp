"""The closed-loop frequency comparison does not establish real loop stability."""
import gzip
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc086_closed_linear_loop import ROOT,PRIOR,FRACTIONS,FREQS,reference


class BMC086ClosedLinearLoopTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc086-closed-linear-loop-777.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"83137f5778db9704e76b7121b17fa866302ec047556e79f70f4568e383c527c3")
        s=json.loads(raw);packed=(ROOT/s["full_receipt_path"]).read_bytes()
        self.assertEqual(sha256(packed).hexdigest(),s["full_receipt_gzip_sha256"])
        full=gzip.decompress(packed);self.assertEqual(sha256(full).hexdigest(),s["full_receipt_uncompressed_sha256"])
        r=json.loads(full)
        self.assertEqual(r["prior_graph_receipt_sha256"],PRIOR)
        self.assertEqual(len(r["rows"]),22*len(FRACTIONS)*len(FREQS))
        self.assertEqual((r["passes"],r["prior_refused_bias_conditions_retained"]),(704,50))
        for row in r["rows"]:
            expected,den=reference(row["imposed_incremental_resistance_ohm"],row["electrical_resonance_fraction"],row["frequency_hz"])
            self.assertLessEqual(max(abs(complex(*a)-b)for a,b in zip(row["actual"],expected)),r["limit"])
            self.assertAlmostEqual(row["abs_return_denominator"],abs(den),places=12)
        self.assertGreater(r["wrong_post_output_feedback_pickoff_error"],1.3)
        self.assertFalse(r["actual_loop_stability_and_limit_cycle_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
