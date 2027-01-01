"""Retain both the interval's input-voltage meaning and functional refusal."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc107_overlap_brackets import ROOT
class BMC107OverlapBracketsTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc107-overlap-brackets-1000.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"e4f854f58db6d447bc82fd005294898394a82077fedc47abb69e39d15c3faf8e")
        r=json.loads(raw)
        self.assertEqual((len(r["rows"]),r["numeric_passes"],r["bracket_passes"],r["inside_overlap_holdouts"]),(16,16,16,8))
        for q in r["boundaries"]:
            self.assertLess(q["both_zero_crossing_v"],0)
            self.assertGreater(q["only_zero_crossing_v"],4.7)
            self.assertAlmostEqual(q["static_overlap_interval_v"],q["only_zero_crossing_v"]-q["both_zero_crossing_v"])
        self.assertEqual(r["previous_asymmetric_refusals_retained"],4)
        self.assertFalse(r["physical_duration_and_device_recovery_qualified"])
