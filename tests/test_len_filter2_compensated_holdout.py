"""Fresh compensated candidate holdout; original refusals and scope retained."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_filter2_compensated_holdout import ROOT,PRIOR_SHA,FRESH_COMP_TONES
from scripts.check_len_filter2_high_rate_causal import BASE,CASES,harness
from scripts.check_len_filter2_output_fit import LIMITS
from scripts.check_len_filter2_direct_causal import IDLE


class Filter2CompensatedHoldoutTests(TestCase):
    def test_exact_fresh_candidate_all_actual_observations(self):
        raw=(ROOT/"database/source-revision-audits/len-filter2-compensated-holdout-436.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), "89098319f82184599ff0fabf4d8ba78dcaab741d6cb4efd32859b19dc3ee1922")
        r=json.loads(raw);result=r["result"]
        self.assertEqual(r["prior_receipt_sha256"],PRIOR_SHA)
        self.assertEqual(r["fresh_tones_hz"],[list(fs) for fs in FRESH_COMP_TONES])
        self.assertTrue(result["fresh_holdout"])
        self.assertTrue(r["original_refusals_retained"])
        self.assertFalse(r["real_time_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        self.assertEqual(r["physical_fidelity"],"not_run")
        prior=json.loads((ROOT/"database/source-revision-audits/len-filter2-high-rate-compensated-435.json").read_bytes())
        for old,new,(mode,rate) in zip(prior["hosts"],result["hosts"],CASES):
            self.assertEqual(old["identity"]["source_sha256"],new["identity"]["source_sha256"])
            self.assertEqual(old["identity"]["generated_cpp_sha256"],new["identity"]["generated_cpp_sha256"])
            self.assertEqual(new["identity"]["harness_sha256"],sha256(harness(rate//BASE,FRESH_COMP_TONES).encode()).hexdigest())
        self.assertEqual(len(result["observations"]),24)
        self.assertEqual(sum(v["active"] for v in result["observations"]),12)
        for v in result["observations"]:
            for k in ("absolute","wire_relative"):
                m=v[k]
                self.assertTrue(m["pass"])
                if v["active"]:
                    self.assertLessEqual(m["db"],LIMITS[0]);self.assertLessEqual(m["deg"],LIMITS[1])
                else:self.assertLessEqual(m["idle_v"],IDLE)
