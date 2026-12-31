"""Exact mathematical delta coefficient screen, preserve HP and runtime limits."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_filter2_delta_precision import ROOT, measure


class Filter2DeltaPrecisionTests(TestCase):
    def test_frozen_delta_and_ordinary_refusals(self):
        raw=(ROOT/"database/source-revision-audits/len-filter2-delta-precision-426.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), "acb3aa6a91199716f1bdc810c644ba5ff54fb4ff35fed94e12e688c983949513")
        r=json.loads(raw)
        self.assertEqual([v["delta_float64_pass"] for v in r["counts"]],[0,8,16,24])
        self.assertEqual([v["delta_binary32_pass"] for v in r["counts"]],[0,8,16,16])
        self.assertEqual([v["ordinary_binary32_pass"] for v in r["counts"]],[0,2,0,0])
        self.assertLess(max(v["float64_identity_relative_error"] for v in r["rows"]),1e-6)
        hp=[v for v in r["rows"] if v["mode"]=="hp"]
        self.assertEqual(len(hp),8)
        self.assertTrue(all(not v["binary32"]["two_holdouts_pass"] for v in hp))
        for flag in ("actual_state_updates_qualified","actual_resampling_qualified","compiled_DSP_qualified","whole_circuit_DSP_qualified"):
            self.assertFalse(r[flag])
        self.assertTrue(r["original_binary32_refusals_retained"])

    def test_recompute_fixed_population(self):
        self.assertEqual([v["delta_binary32_pass"] for v in measure()["counts"]],[0,8,16,16])
