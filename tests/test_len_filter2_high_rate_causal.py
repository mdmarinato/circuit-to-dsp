"""Actual selected causal high-rate signal receipts; no real-time or hardware claim."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_filter2_high_rate_causal import ROOT,CASES,TONES,SETTLE,WINDOW,BASE,DELAY,harness
from scripts.check_len_filter2_high_rate_native import selected,source
from scripts.check_len_filter2_output_fit import LIMITS
from scripts.check_len_filter2_direct_causal import IDLE


class Filter2HighRateCausalTests(TestCase):
    def test_exact_actual_high_factor_signal_population(self):
        raw=(ROOT/"database/source-revision-audits/len-filter2-high-rate-causal-430.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), "27aeeafe3a4484744208ed4beae4162342e6d6a5febe26077dd00efeabc3aacd")
        r=json.loads(raw)
        self.assertFalse(r["real_time_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        self.assertEqual(r["physical_fidelity"],"not_run")
        self.assertEqual((r["base_rate_hz"],r["latency_samples"]),(BASE,DELAY))
        self.assertEqual((r["settle_samples"],r["window_samples"]),(SETTLE,WINDOW))
        self.assertEqual(r["tones_hz"],[list(fs) for fs in TONES])
        fits=selected()
        self.assertEqual(len(r["hosts"]),3)
        self.assertEqual(len(r["observations"]),24)
        for host,(mode,rate) in zip(r["hosts"],CASES):
            self.assertEqual((host["mode"],host["rate_hz"]),(mode,rate))
            self.assertTrue(host["repeat_exact"])
            self.assertEqual(host["identity"]["source_sha256"],sha256(source(fits,mode,rate).encode()).hexdigest())
            self.assertEqual(host["identity"]["harness_sha256"],sha256(harness(rate//BASE).encode()).hexdigest())
            group=[v for v in r["observations"] if v["mode"]==mode]
            self.assertEqual(sum(v["active"] for v in group),4)
            self.assertEqual(sum(not v["active"] for v in group),4)
            for v in group:
                for criterion in ("absolute","wire_relative"):
                    result=v[criterion]
                    self.assertTrue(result["pass"])
                    if v["active"]:
                        self.assertLessEqual(result["db"],LIMITS[0])
                        self.assertLessEqual(result["deg"],LIMITS[1])
                    else:self.assertLessEqual(result["idle_v"],IDLE)
