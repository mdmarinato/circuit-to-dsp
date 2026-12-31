"""Fresh actual causal holdout: retain two refusals rather than widen thresholds."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_filter2_high_rate_causal_holdout import ROOT,PRIOR_SHA,HOLDOUT_TONES
from scripts.check_len_filter2_high_rate_causal import CASES,BASE,DELAY,SETTLE,WINDOW,harness
from scripts.check_len_filter2_output_fit import TRAIN,HOLDOUT,LIMITS
from scripts.check_len_filter2_fit_holdout import FREQS
from scripts.check_len_filter2_direct_causal import IDLE


class Filter2HighRateCausalHoldoutTests(TestCase):
    def test_actual_fresh_refusals_and_exact_kernel_continuity(self):
        raw=(ROOT/"database/source-revision-audits/len-filter2-high-rate-causal-holdout-431.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), "add3a581772ccb12e11c56949af16a0c22d2d563f6cc66845bbb8c715e2fd1c0")
        r=json.loads(raw);result=r["result"]
        self.assertEqual(r["prior_receipt_sha256"],PRIOR_SHA)
        self.assertTrue(r["prior_results_retained"])
        self.assertFalse(r["real_time_qualified"])
        self.assertEqual(r["physical_fidelity"],"not_run")
        self.assertEqual(result["tones_hz"],[list(fs) for fs in HOLDOUT_TONES])
        self.assertFalse({f for fs in HOLDOUT_TONES for f in fs} & (set(TRAIN)|set(HOLDOUT)|set(FREQS)))
        self.assertEqual((result["settle_samples"],result["window_samples"],result["latency_samples"]),
                         (SETTLE,WINDOW,DELAY))
        prior=json.loads((ROOT/"database/source-revision-audits/len-filter2-high-rate-causal-430.json").read_bytes())
        for old,new,(mode,rate) in zip(prior["hosts"],result["hosts"],CASES):
            self.assertEqual(old["identity"]["source_sha256"],new["identity"]["source_sha256"])
            self.assertEqual(old["identity"]["generated_cpp_sha256"],new["identity"]["generated_cpp_sha256"])
            self.assertEqual(new["identity"]["harness_sha256"],sha256(harness(rate//BASE,HOLDOUT_TONES).encode()).hexdigest())
            self.assertTrue(new["repeat_exact"])
        self.assertEqual(len(result["observations"]),24)
        failed={(v["mode"],v["driver"],v["output"],v["hz"]) for v in result["observations"]
                if not v["absolute"]["pass"] or not v["wire_relative"]["pass"]}
        self.assertEqual(failed,{("lp",2,1,90),("hp",1,1,40)})
        for v in result["observations"]:
            for criterion in ("absolute","wire_relative"):
                q=v[criterion]
                expected=(q["db"]<=LIMITS[0] and q["deg"]<=LIMITS[1]) if v["active"] else q["idle_v"]<=IDLE
                self.assertEqual(q["pass"],expected)
