"""Keep raw repeated-root numerical refusals separate from exact factorization."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc086_linear_loop_poles import ROOT,PRIOR,FRACTIONS,check


class BMC086LinearLoopPolesTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc086-linear-loop-poles-780.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"cc921cd762f9a500d97c14c9d1ce3ad95c1012a7e08de41953b018123481c959")
        r=json.loads(raw)
        self.assertEqual(r["prior_graph_receipt_sha256"],PRIOR)
        self.assertEqual(len(r["rows"]),22*len(FRACTIONS))
        self.assertEqual((r["passes"],r["raw_expanded_root_refusals_retained"],r["zero_feedback_factored_passes"]),(66,22,22))
        for row in r["rows"]:
            self.assertTrue(row["stable_under_margin"])
            self.assertEqual(row["pass"],row["resonance_fraction"]!=0.)
            if row["pass"]:
                self.assertLessEqual(row["max_scaled_pair_error"],r["scaled_pair_limit"])
        for row in r["zero_feedback_factored_recheck"]:
            self.assertTrue(row["pass"])
            self.assertEqual(sum(x==[-1.,0.]for x in row["scaled_factored_poles"]),4)
        self.assertFalse(r["unstable_mutant"]["stable_under_margin"])
        self.assertFalse(r["unstable_mutant"]["agreement_pass"])
        self.assertFalse(r["actual_fitted_TL074_and_nonlinear_loop_stability_qualified"])

    def test_independent_mutant(self):
        self.assertTrue(check(1000.,.5)["agreement_pass"])
        self.assertFalse(check(1000.,.5,mutant=True)["stable_under_margin"])
