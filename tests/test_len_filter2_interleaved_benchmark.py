"""Counterbalanced real timing preserves the original speedup gate."""
import json,statistics
from hashlib import sha256
from unittest import TestCase
from scripts.check_len_filter2_interleaved_benchmark import ROOT,NAMES,ORDERS,ACCEPT_MIN_SPEEDUP

class Filter2InterleavedBenchmarkTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-filter2-interleaved-benchmark-612.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"aa24d21d3664dc0950bff90df234cf3f74712beb4ec6ca8a1142fc4022f82db2")
        r=json.loads(raw);self.assertEqual(r["minimum_speedup_target"],ACCEPT_MIN_SPEEDUP)
        self.assertEqual(r["runs_per_host_mode"],6)
        for v in r["rows"]:
            runs=v["counterbalanced_runs"]
            self.assertEqual([tuple(p["order"])for p in runs],list(ORDERS))
            med={k:statistics.median(p[k]["wall_seconds"]for p in runs)for k in NAMES}
            self.assertEqual(v["median_wall_seconds"],med)
            for k in NAMES[1:]:
                self.assertAlmostEqual(v["speedups_vs_historical"][k],med["historical"]/med[k])
                self.assertEqual(v["speedup_target_met"][k],med["historical"]/med[k]>=ACCEPT_MIN_SPEEDUP)
                self.assertEqual(v["speedup_target_met"][k],v["mode"]=="hp")
        self.assertFalse(r["callback_deadline_tested"])
        self.assertFalse(r["real_time_qualified"])
