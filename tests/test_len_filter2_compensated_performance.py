"""Review measured exact workload; do not convert throughput into realtime proof."""
from hashlib import sha256
import json
import math
import statistics
from unittest import TestCase
from scripts.check_len_filter2_compensated_performance import ROOT,PRIOR_SHA,REPEATS


class Filter2CompensatedPerformanceTests(TestCase):
    def test_frozen_workload_timing_and_scope(self):
        raw=(ROOT/"database/source-revision-audits/len-filter2-compensated-performance-437.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), "d7b82582bf09245c02fb2ad8710ddacde8588134ca0f29d01f57262d8445cf9f")
        r=json.loads(raw)
        self.assertEqual(r["prior_receipt_sha256"],PRIOR_SHA)
        self.assertEqual(r["repeat_count"],REPEATS)
        self.assertTrue(r["compiler_time_excluded"])
        for k in ("audio_device_tested","callback_deadline_tested","real_time_qualified","whole_circuit_DSP_qualified"):
            self.assertFalse(r[k])
        self.assertEqual(r["physical_fidelity"],"not_run")
        old=json.loads((ROOT/"database/source-revision-audits/len-filter2-compensated-holdout-436.json").read_bytes())["result"]
        self.assertEqual(len(r["rows"]),3)
        for v,p in zip(r["rows"],old["hosts"]):
            self.assertEqual(v["identity"],p["identity"])
            self.assertEqual(v["output_sha256"],p["observations_sha256"])
            self.assertEqual(len(v["timings"]),REPEATS)
            self.assertTrue(all(math.isfinite(x["wall_seconds"]) and x["wall_seconds"]>0 for x in v["timings"]))
            self.assertEqual(v["median_wall_seconds"],statistics.median(x["wall_seconds"] for x in v["timings"]))
            self.assertAlmostEqual(v["median_audio_seconds_per_wall_second"],v["input_audio_seconds"]/v["median_wall_seconds"])
