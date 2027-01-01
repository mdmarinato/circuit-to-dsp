"""Near-boundary holdouts retain all earlier logic refusals."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc107_logic_boundary import ROOT
class BMC107LogicBoundaryTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc107-logic-boundary-995.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"bdbf358473f97c27a0c7e5e7cf1ce4ecc0045e2c7aeba8e0df0abf4efece4650")
        r=json.loads(raw)
        self.assertEqual((len(r["rows"]),r["numeric_passes"],r["boundary_side_passes"]),(16,16,16))
        self.assertEqual(r["below_boundary_refusals"],8)
        self.assertEqual(r["prior_weak_swing_logic_refusals_retained"],12)
        for q in r["rows"]:
            self.assertEqual(q["expected_word_observed"],q["factor"]>1)
            self.assertEqual(q["min_signed_decision_margin_v"]>0,q["factor"]>1)
        self.assertFalse(r["actual_device_minimum_swing_or_timing_qualified"])
