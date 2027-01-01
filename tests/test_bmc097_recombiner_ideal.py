"""Check all conditional normalization masks without physical diode promotion."""
import itertools
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc097_recombiner_ideal import ROOT,PRIOR,TOTALS,MASKS,RETURNS,LOADS,reference


class BMC097RecombinerIdealTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc097-recombiner-ideal-726.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"1fdbab6079452a9a592a2552beb41d48ef4c85ac49618c5344fe772e7f432fde")
        r=json.loads(raw)
        self.assertEqual(r["prior_receipt_sha256"],PRIOR)
        self.assertEqual(r["passes"],120)
        self.assertEqual({(x["forced_pre_split_total_v"],tuple(x["patched_return_mask"]),tuple(x["external_return_v"]),x["load_ohm"])for x in r["rows"]},
                         set(itertools.product(TOTALS,MASKS,RETURNS,LOADS)))
        for row in r["rows"]:
            want=reference(row["forced_pre_split_total_v"],row["patched_return_mask"],row["external_return_v"],row["load_ohm"])
            self.assertEqual(row["expected"],want)
            self.assertLessEqual(max(abs(a-b)for a,b in zip(row["actual"],want)),r["voltage_limit_v"])
        self.assertTrue(all(v>.08 for v in r["mutant_output_errors_v"].values()))
        self.assertTrue(r["mathematical_zero_only"])
        self.assertEqual(r["actual_diode_zero_branch_refusals_retained"],16)
        self.assertFalse(r["physical_jacks_and_board_polarity_qualified"])
        self.assertFalse(r["actual_diode_and_opamp_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])

    def test_no_polarity_leak_in_ideal_hypothesis(self):
        wrong=reference(5.,(True,True),(-.8,.7),100000.)
        self.assertEqual(wrong[-1],0.)
        pos=reference(1.,(False,False),(-.8,.7),100000.)
        neg=reference(-1.,(False,False),(-.8,.7),100000.)
        self.assertAlmostEqual(pos[-1],-neg[-1])
