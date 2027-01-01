"""Check the conditional direction candidate and preserve the exact boundary refusals."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc079_direction_candidate import ROOT,PRIOR,TL074_SHA,CONFIGS,FRACTIONS,BUFFERS


class BMC079DirectionCandidateTests(TestCase):
    def test_exact_receipt_and_denominator(self):
        raw=(ROOT/"database/source-revision-audits/bmc079-direction-candidate-753.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"d13b7afaf283de243e2cee528bc9164c78237fdd42481bc29c7cb00f48d51ac6")
        r=json.loads(raw)
        self.assertEqual((r["source_sha256"],r["model_sha256"]),(PRIOR,TL074_SHA))
        self.assertEqual((r["passes"],r["tested"],r["sign_passes"],r["equal_threshold_refusals"]),(252,252,252,72))
        self.assertEqual(len(r["rows"]),len(CONFIGS)*len(FRACTIONS)*len(BUFFERS)*9)
        for row in r["rows"]:
            lo,hi=row["ideal_thresholds_v"]
            d=row["forced_delay_v"]
            if d in (lo,hi):
                self.assertEqual(row["status"],"refused_equal_ideal_threshold")
                self.assertNotIn("actual",row)
            else:
                self.assertEqual(row["actual_high"],[lo>d,d>hi])
                self.assertFalse(all(row["actual_high"]))
                self.assertLessEqual(row["node_error_v"],r["node_limit_v"])
        self.assertLess(r["wrong_rise_polarity_raw_v"],0)
        self.assertFalse(r["actual_comparator_and_gate_timing_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
