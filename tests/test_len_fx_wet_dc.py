"""Forced external port impedance cannot be promoted to actual ABE output."""
from hashlib import sha256
import json
from collections import Counter
from unittest import TestCase
from scripts.check_len_fx_wet_dc import ROOT,nominal,deck

class LenFXWetDCTest(TestCase):
    def test_actual_receipt_same_original_feedback(self):
        raw=(ROOT/"database/source-revision-audits/len-fx-wet-dc-555.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"bc64daad368f07521ed547b7dd5fc6325b842622e6547081c275e27cbd6bad76")
        r=json.loads(raw);self.assertEqual((r["cases"],r["passes"]),(25,17))
        self.assertEqual(Counter(x["guard_refusal"]for x in r["rows"]),{None:17,"no_direct_DC_feedback_at_ideal_forced_port":5,"ideal_requested_output_outside_declared_linear_interval":3})
        zero=next(x for x in r["rows"]if x["conditional_output_port_resistance_ohm"]==0 and x["forced_source_positive_V"]==x["forced_source_negative_V"]==0)
        self.assertIsNone(zero["ideal_V"]);self.assertGreater(abs(zero["actual_V"][2]),2)
        self.assertLess(max(x["output_absolute_error_V"]for x in r["rows"]if x["pass"]),.003)
        self.assertFalse(r["actual_ABE_output_impedance_verified"]);self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_ideal_boundary_and_source_feedback_not_rewired(self):
        self.assertIsNone(nominal(0,.1,-.1))
        self.assertAlmostEqual(nominal(100,.1,-.1)[2],4.4)
        self.assertAlmostEqual(nominal(1000,.1,-.1)[2],.44)
        self.assertAlmostEqual(nominal(10,.1,-.1)[2],44.)
        d=deck("MODEL",0,0,0)
        self.assertIn("Rfeedbackport portminus wet 2.2k",d)
        self.assertIn("Cfeedback minus wet 470p",d)
        self.assertNotIn("Rfeedbackport minus wet 2.2k",d)
