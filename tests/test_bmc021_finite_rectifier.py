"""Finite equation proof does not erase original ideal-target refusals."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc021_finite_rectifier import ROOT,oracle,FINITE_LIMIT

class BMC021FiniteRectifierTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc021-finite-rectifier-844.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"476db416626becec94472769a42cb45180760fba3abf53da0d8f455cdd0b7d51")
        r=json.loads(raw)
        self.assertEqual((r["finite_passes"],len(r["rows"])),(36,36))
        self.assertEqual((r["original_ideal_refusals_retained"],r["holdout_ideal_refusals"],r["zero_branch_refusals_retained"]),(3,3,3))
        self.assertLessEqual(max(q["finite_error_v"]for q in r["rows"]),FINITE_LIMIT)
        self.assertTrue(r["all_imposed_branch_currents_forward"])
        self.assertFalse(r["actual_diode_IV_or_amplifier_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_zero_refused_and_branch_current(self):
        with self.assertRaises(ValueError):oracle(0.,.6)
        for v in (-1.,1.):
            vals,current=oracle(v,.6)
            self.assertGreater(current,0.)
            self.assertAlmostEqual(vals[-1],-1.,places=4)
