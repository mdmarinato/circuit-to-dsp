"""Preserve held-out actual ngspice evidence and fixed profile scope."""
import hashlib
import json
import itertools
from unittest import TestCase
from scripts.check_ideal_trimmed_balanced_holdout import ROOT, PRIOR, TRIMS, FRACTIONS, source


class IdealTrimmedBalancedHoldoutTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/ideal-trimmed-balanced-holdout-720.json").read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),
                         "dfb2964e1bbcc8ab5d6aa2712166c932027e10ee8d766ac0131bac011db44c96")
        r=json.loads(raw)
        self.assertEqual(r["prior_receipt_sha256"],PRIOR)
        self.assertEqual((r["passes"],r["scalar_comparisons_per_host"]),(16,153600))
        self.assertEqual({(x["trim_total_ohm"],x["lane"])for x in r["rows"]},
                         set(itertools.product(TRIMS,range(8))))
        for row in r["rows"]:
            self.assertEqual(row["fraction"],FRACTIONS[row["lane"]])
            self.assertEqual(row["source_sha256"],hashlib.sha256(source(row["trim_total_ohm"]).encode()).hexdigest())
            self.assertLessEqual(row["JS_max_error_v"],r["limit_v"])
            self.assertLessEqual(row["native_max_error_v"],r["limit_v"])
        self.assertFalse(r["actual_eight_channel_package_and_supply_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
