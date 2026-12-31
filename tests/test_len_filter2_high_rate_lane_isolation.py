"""Actual full-stream isolation controls, retain simultaneous idle refusal."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_filter2_high_rate_lane_isolation import ROOT,DIRECT_SHA,CAUSAL_SHA


class Filter2HighRateLaneIsolationTests(TestCase):
    def test_actual_isolation_and_preserved_metric(self):
        raw=(ROOT/"database/source-revision-audits/len-filter2-high-rate-lane-isolation-433.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), "3c61eaf7d5551cdbe2f1ab65331d196a95a03f3579ef81be2eb2640b889908f8")
        r=json.loads(raw)
        self.assertEqual(r["direct_receipt_sha256"],DIRECT_SHA)
        self.assertEqual(r["causal_receipt_sha256"],CAUSAL_SHA)
        self.assertTrue(r["original_idle_refusals_retained"])
        self.assertFalse(r["hardware_isolation_verified"])
        self.assertEqual(len(r["rows"]),4)
        for v in r["rows"]:
            self.assertTrue(v["absent_channel_peak_zero"])
            if v["only_driver"]==1:
                self.assertTrue(v["above_prior_idle_limit"])
                self.assertGreater(v["out1_90Hz_over_nominal_other_tone"],1e-8)
            else:
                self.assertFalse(v["above_prior_idle_limit"])
                self.assertEqual(v["out1_90Hz_over_nominal_other_tone"],0)
        prior=json.loads((ROOT/"database/source-revision-audits/len-filter2-high-rate-native-holdout-432.json").read_bytes())
        lp=next(v for v in prior["causal_refusal_comparisons"] if v["mode"]=="lp")
        actual={v["path"]:v["out1_90Hz_over_nominal_other_tone"] for v in r["rows"] if v["only_driver"]==1}
        self.assertLess(abs(actual["direct"]-lp["direct"]["idle_v"]),1e-15)
        self.assertLess(abs(actual["causal"]-lp["causal_absolute"]["idle_v"]),1e-15)
