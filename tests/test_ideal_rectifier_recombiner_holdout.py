"""Maintain exact independent PWL evidence and generic scope."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_ideal_rectifier_recombiner_holdout import ROOT,PRIOR,MASKS


class IdealRectifierRecombinerHoldoutTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/ideal-rectifier-recombiner-holdout-733.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"97050f59b50160a85dd9404ab9fd36ad24643fa20390a32a3d0b190afd0c09f3")
        r=json.loads(raw)
        self.assertEqual(r["prior_receipt_sha256"],PRIOR)
        self.assertEqual((r["passes"],r["scalar_comparisons_per_host"]),(4,172800))
        self.assertEqual({tuple(row["fixed_return_mask"])for row in r["rows"]},set(MASKS))
        for row in r["rows"]:
            self.assertTrue(row["pass"])
            self.assertLessEqual(row["JS_max_error_v"],r["limit_v"])
            self.assertLessEqual(row["native_max_error_v"],r["limit_v"])
        self.assertFalse(r["actual_diode_switching_and_hardware_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
