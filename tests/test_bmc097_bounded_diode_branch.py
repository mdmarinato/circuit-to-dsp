"""Do not extrapolate the exact typical graph or fill zero switching."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc097_bounded_diode_branch import ROOT,PRIOR,GRAPH,oracle


class BMC097BoundedDiodeBranchTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc097-bounded-diode-729.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"76565be94945656c59620b60d12c805513009af8f3c3bacc7d263ba03ee60e55")
        r=json.loads(raw)
        self.assertEqual((r["prior_receipt_sha256"],r["graph_receipt_sha256"]),(PRIOR,GRAPH))
        self.assertEqual((r["interpolated"],r["passes"],r["below_domain_refused"],r["above_domain_refused"],r["zero_refused"]),
                         (60,60,30,6,8))
        graph=json.loads((ROOT/"database/source-revision-audits/len-mixer2-detector-evidence-261.json").read_bytes())["diode_family_typical_low_current_graph"]
        for row in r["rows"]:
            want=oracle(row["desired_sign"],row["input_v"],row["source_resistance_ohm"],row["load_ohm"],graph)
            self.assertEqual(row["status"],want["status"])
            if row["status"]in("active","bypass"):
                self.assertEqual(row["expected"],want["expected"])
                self.assertTrue(row["within_segment"] and row["numeric_pass"])
            else:
                self.assertNotIn("actual",row)
                self.assertNotIn("expected",row)
        self.assertTrue(all(v>.3 for v in r["pre_diode_feedback_mutants_v"].values()))
        self.assertFalse(r["actual_reverse_leakage_and_zero_crossing_qualified"])
        self.assertFalse(r["actual_fitted_diode_and_opamp_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
