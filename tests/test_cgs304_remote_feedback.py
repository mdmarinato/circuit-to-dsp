"""Actual numerical agreement does not remove impossible rail demand."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_cgs304_remote_feedback import ROOT,reference

class CGS304RemoteFeedbackTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/cgs304-remote-feedback-651.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"ca5d7f2547ffa8f9d825b37f61124cc70e82cb5ea18618908bd907264d8fd10e")
        r=json.loads(raw)
        self.assertEqual((r["cases"],r["numeric_passes"],r["within_nominal_rail_voltage_only"]),(25,25,23))
        self.assertEqual(len([x for x in r["rows"]if not x["within_nominal_rail_voltage_only"]]),2)
        self.assertGreater(r["wrong_feedback_before_series_error_V"],1.)
        self.assertFalse(r["actual_current_limit_stability_and_TL072_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])

    def test_feedback_load_stress(self):
        self.assertLess(reference(5,100)[1],-12.)
        self.assertAlmostEqual(reference(5,10000)[2],-5.,places=4)
