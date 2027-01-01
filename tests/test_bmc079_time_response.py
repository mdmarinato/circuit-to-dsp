"""Preserve passive response and conditional decision ambiguity."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc079_time_response import ROOT,PRIOR,FRACTIONS,THRESHOLD_FRACTIONS


class BMC079TimeResponseTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc079-time-response-750.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"394d2fb75c5813dac01e72a79ca9796bb0570b273783e21cf47eda8daf52d7d1")
        r=json.loads(raw)
        self.assertEqual(r["prior_receipt_sha256"],PRIOR)
        self.assertEqual((r["passes"],r["frames_per_case"]),(4,8192))
        self.assertEqual(tuple(x["electrical_time_fraction"]for x in r["rows"]),FRACTIONS)
        checks=[c for row in r["rows"]for c in row["conditional_decisions"]]
        self.assertEqual(sum(c["checked_frames"]for c in checks),98299)
        self.assertEqual(sum(c["equality_margin_refused_frames"]for c in checks),5)
        self.assertEqual(sum(c["mismatches"]for c in checks),0)
        for row in r["rows"]:
            self.assertLessEqual(row["max_error_v"],r["voltage_limit_v"])
            self.assertEqual(tuple(tuple(c["threshold_electrical_fractions"])for c in row["conditional_decisions"]),THRESHOLD_FRACTIONS)
        self.assertGreater(r["wrong_time_pot_error_v"],1.)
        self.assertFalse(r["actual_comparator_logic_timing_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
