"""Conditional clock input threshold with explicit source impedance."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc112_clock_threshold import ROOT,reference
class BMC112ClockThresholdTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc112-clock-threshold-1041.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"b4a0f121f75c1b536bb9c8303d6ad6b84fe0934dbbe7e14a36ad45822679a138")
        r=json.loads(raw)
        self.assertEqual((len(r["rows"]),r["passes"]),(42,42))
        for q in r["rows"]:
            w=reference(q["forced_rail_v"],q["source_v"],q["source_series_ohm"])
            self.assertLessEqual(max(abs(a-b)for a,b in zip(q["actual_v"],w)),r["limit_v"])
            self.assertEqual(q["ideal_inverting_output_high"],q["input_over_threshold_margin_v"]<0)
        self.assertFalse(r["actual_TL062_clock_recognition_and_CMOS_timing_qualified"])
