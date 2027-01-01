"""A stricter solver does not erase the original finite-gain refusal."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc041_precision_recheck import ROOT,PRIOR,OPTIONS,LIMIT,independent


class BMC041PrecisionRecheckTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc041-precision-recheck-787.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"15afab94c3eb20741c4f82f06a6150856ceda529abf9fe81b22e0c796e4c40e2")
        r=json.loads(raw)
        self.assertEqual((r["prior_receipt_sha256"],r["solver_options"],r["limit_v"]),(PRIOR,OPTIONS,LIMIT))
        self.assertEqual((len(r["rows"]),r["passes"],r["prior_rail_refusals_retained"]),(8,7,22))
        self.assertTrue(r["original_numerical_refusal_retained"])
        self.assertFalse(r["original_refusal_recovered_in_separate_solver"])
        original=json.loads((ROOT/"database/source-revision-audits/bmc041-four-outputs-786.json").read_text())
        for row in r["rows"]:
            want=independent(original["rows"][row["prior_row_index"]])
            self.assertLess(max(abs(a-b)for a,b in zip(row["high_precision_expected"],want)),1e-14)
            self.assertLess(row["original_oracle_delta_v"],1e-14)
        self.assertGreater(r["rows"][0]["max_error_v"],LIMIT)
        self.assertFalse(r["whole_circuit_DSP_qualified"])
