"""Architecture-specific SIMD timing is still subject to the same gate."""
from hashlib import sha256
import json,statistics
from unittest import TestCase
from scripts.check_len_filter2_sse2_benchmark import ROOT,NAMES,ORDERS,ACCEPT_MIN_SPEEDUP

class Filter2SSE2BenchmarkTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-filter2-sse2-benchmark-615.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"5b94e1c809c938363d8357d7d4409ae806987234f1e7f7f60f7a54d2c926e800")
        r=json.loads(raw);self.assertEqual(r["runs_per_host_mode"],6)
        self.assertEqual(r["minimum_speedup_target"],ACCEPT_MIN_SPEEDUP)
        for v in r["rows"]:
            runs=v["counterbalanced_runs"];self.assertEqual([tuple(p["order"])for p in runs],list(ORDERS))
            med={k:statistics.median(p[k]["wall_seconds"]for p in runs)for k in NAMES}
            self.assertEqual(v["median_wall_seconds"],med)
            for k in NAMES[1:]:
                self.assertAlmostEqual(v["speedups_vs_historical"][k],med["historical"]/med[k])
                self.assertFalse(v["speedup_target_met"][k])
        self.assertFalse(r["real_time_qualified"])
