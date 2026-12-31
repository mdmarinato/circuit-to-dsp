"""Exact mathematical coefficient precision screen; no real execution claim."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_filter2_high_rate_precision import ROOT, measure


class Filter2HighRatePrecisionTests(TestCase):
    def test_frozen_binary32_refusals(self):
        raw = (ROOT/"database/source-revision-audits/len-filter2-high-rate-precision-425.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), "e74285cc384efe93c30a7484404e0bd3d8a23ebe812dba5ca6f649b63299a789")
        r = json.loads(raw)
        self.assertEqual([v["population"] for v in r["counts"]], [0,8,16,24])
        self.assertEqual([v["float64_pass"] for v in r["counts"]], [0,8,16,24])
        self.assertEqual([v["binary32_pass"] for v in r["counts"]], [0,2,0,0])
        self.assertEqual([v["binary32_stable"] for v in r["counts"]], [0,8,16,24])
        for k in ("compiled_DSP_qualified","actual_resampling_qualified","whole_circuit_DSP_qualified"):
            self.assertFalse(r[k])
        self.assertEqual(r["physical_fidelity"], "not_run")

    def test_recomputed_counts(self):
        r = measure()
        self.assertEqual(len(r["rows"]),48)
        self.assertEqual([v["binary32_pass"] for v in r["counts"]], [0,2,0,0])
