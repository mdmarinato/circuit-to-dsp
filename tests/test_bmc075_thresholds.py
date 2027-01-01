"""Passive threshold source validation, not a switching model."""
import itertools
import json
import math
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc075_thresholds import ROOT,PRIOR,RAILS,LOADS,reference


class BMC075ThresholdTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc075-thresholds-736.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"12376ac329ae74e45d553ef9dc8e665230038863c339a94a78aeebe36ddcf841")
        r=json.loads(raw)
        self.assertEqual(r["prior_receipt_sha256"],PRIOR)
        self.assertEqual(r["passes"],81)
        self.assertEqual({(x["forced_rail_magnitude_v"],*x["hypothetical_loads_ohm"])for x in r["rows"]},
                         set(itertools.product(RAILS,LOADS,LOADS,LOADS)))
        for row in r["rows"]:
            wanted=reference(row["forced_rail_magnitude_v"],*row["hypothetical_loads_ohm"])
            # The immutable archived LAPACK result differs from the exact
            # rational oracle by at most two representable binary64 steps.
            for archived,exact in zip(row["expected"],wanted):
                self.assertLessEqual(abs(archived-exact),2*math.ulp(exact))
            self.assertEqual(row["pass"],max(abs(a-b)for a,b in zip(row["actual"],row["expected"]))<=r["limit_v"])
            self.assertLessEqual(max(abs(a-b)for a,b in zip(row["actual"],wanted)),r["limit_v"])
        for archived,exact in zip(r["nominal_no_load_v"],reference(12.,None,None,None)):
            self.assertLessEqual(abs(archived-exact),2*math.ulp(exact))
        self.assertGreater(r["wrong_ladder_error_v"],1.)
        self.assertFalse(r["actual_comparator_input_loading_qualified"])
        self.assertFalse(r["actual_CD4066_control_and_switch_timing_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
