"""Same fresh tones direct diagnostic, keep original causal refusals."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_filter2_high_rate_native_holdout import ROOT,DIRECT_SHA,CAUSAL_SHA,FRESH_LOW_TONES
from scripts.check_len_filter2_high_rate_native import CASES,harness


class Filter2HighRateNativeHoldoutTests(TestCase):
    def test_exact_direct_and_causal_comparison(self):
        raw=(ROOT/"database/source-revision-audits/len-filter2-high-rate-native-holdout-432.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), "5ca1877573928c71b5462eeac8112fbaa21365cb62238bf0d1d3f9199967bb2c")
        r=json.loads(raw)
        self.assertEqual(r["direct_prior_sha256"],DIRECT_SHA)
        self.assertEqual(r["causal_holdout_sha256"],CAUSAL_SHA)
        self.assertTrue(r["original_causal_refusals_retained"])
        self.assertFalse(r["actual_resampling_qualified"])
        self.assertEqual(r["physical_fidelity"],"not_run")
        self.assertEqual(r["result"]["tones_hz"],[list(fs) for fs in FRESH_LOW_TONES])
        self.assertEqual(len(r["result"]["observations"]),24)
        for row,(mode,rate) in zip(r["result"]["hosts"],CASES):
            self.assertTrue(row["repeat_exact"])
            self.assertEqual(row["identity"]["harness_sha256"],sha256(harness(rate,FRESH_LOW_TONES).encode()).hexdigest())
        lp,hp=r["causal_refusal_comparisons"]
        self.assertEqual((lp["mode"],lp["driver"],lp["output"],lp["hz"]),("lp",2,1,90))
        self.assertFalse(lp["direct"]["pass"])
        self.assertFalse(lp["causal_absolute"]["pass"])
        self.assertEqual((hp["mode"],hp["driver"],hp["output"],hp["hz"]),("hp",1,1,40))
        self.assertTrue(hp["direct"]["pass"])
        self.assertFalse(hp["causal_absolute"]["pass"])
        self.assertFalse(hp["causal_wire_relative"]["pass"])
