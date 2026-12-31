"""Actual compensated state candidate repeat, not a fresh holdout or promotion."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_filter2_high_rate_compensated import ROOT,PRIOR_SHA,compensated_source
from scripts.check_len_filter2_high_rate_native import CASES,selected,source


class Filter2HighRateCompensatedTests(TestCase):
    def test_actual_candidate_receipt_and_unchanged_old_refusals(self):
        raw=(ROOT/"database/source-revision-audits/len-filter2-high-rate-compensated-435.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), "3ec1557ffee0c7a48718526b95a94ccb6660b0a1f0bf379a94e0fad2084dad6f")
        r=json.loads(raw)
        self.assertEqual(r["prior_receipt_sha256"],PRIOR_SHA)
        self.assertTrue(r["original_refusals_retained"])
        self.assertFalse(r["fresh_holdout"])
        self.assertFalse(r["real_time_qualified"])
        self.assertEqual(r["physical_fidelity"],"not_run")
        self.assertEqual(len(r["observations"]),24)
        self.assertTrue(all(v[k]["pass"] for v in r["observations"] for k in ("absolute","wire_relative")))
        prior=json.loads((ROOT/"database/source-revision-audits/len-filter2-high-rate-causal-holdout-431.json").read_bytes())["result"]
        self.assertEqual(sum(not v["absolute"]["pass"] for v in prior["observations"]),2)
        fits=selected()
        for v,old,(mode,rate) in zip(r["hosts"],prior["hosts"],CASES):
            self.assertNotEqual(v["identity"]["source_sha256"],old["identity"]["source_sha256"])
            self.assertEqual(v["identity"]["source_sha256"],sha256(compensated_source(fits,mode,rate).encode()).hexdigest())
            self.assertEqual(v["identity"]["harness_sha256"],old["identity"]["harness_sha256"])
            self.assertEqual(v["wire_observations_sha256"], old["wire_observations_sha256"])
            self.assertEqual(compensated_source(fits,mode,rate).count("mem s"),24)
            self.assertEqual(source(fits,mode,rate).count("mem s"),12)
