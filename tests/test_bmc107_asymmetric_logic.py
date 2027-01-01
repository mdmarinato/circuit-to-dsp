"""Keep simultaneous comparator-input requests as explicit functional refusals."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc107_asymmetric_logic import ROOT,raw_margins
class BMC107AsymmetricLogicTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc107-asymmetric-logic-999.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"d6848f42bcf259588b47d3218e00d5ef99d41d6ce66bb2c30f2f899e35038927")
        r=json.loads(raw)
        self.assertEqual((len(r["rows"]),r["numeric_passes"],r["functional_passes"],r["one_hot_refusals"]),(16,16,12,4))
        for q in r["rows"]:
            self.assertEqual(q["input_margins_v"],raw_margins(q["actual_v"]))
            if q["raw_v"] in ([9,2],[2,9]):
                self.assertTrue(q["observed_input_requests"][0])
                self.assertTrue(q["observed_input_requests"][1 if q["raw_v"]==[9,2]else 2])
                self.assertFalse(q["functional_pass"])
        self.assertEqual((r["prior_weak_swing_refusals_retained"],r["prior_equal_boundary_refusals_retained"]),(12,8))
        self.assertFalse(r["physical_gate_voltage_duration_and_amplifier_recovery_qualified"])
