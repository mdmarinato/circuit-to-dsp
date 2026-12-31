"""Coefficient-only exact delta numerator comparison; no state/host qualification."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_filter2_delta_numerator import ROOT, measure


class Filter2DeltaNumeratorTests(TestCase):
    def test_exact_preserved_prior_refusals_and_new_math_gate(self):
        raw=(ROOT/"database/source-revision-audits/len-filter2-delta-numerator-427.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), "5e20b841d38e0bc9341f2b99fdf892369640a6bc2f5493be724729ea60af0d38")
        r=json.loads(raw)
        self.assertEqual([v["numerator_binary32_pass"] for v in r["counts"]], [0,8,16,24])
        self.assertEqual([v["prior_delta_binary32_pass"] for v in r["counts"]], [0,8,16,16])
        self.assertEqual([v["ordinary_binary32_pass"] for v in r["counts"]], [0,2,0,0])
        self.assertLess(max(v["float64_identity_relative_error"] for v in r["rows"]),1e-6)
        for flag in ("actual_state_updates_qualified","actual_resampling_qualified","compiled_DSP_qualified","whole_circuit_DSP_qualified"):
            self.assertFalse(r[flag])
        self.assertTrue(r["original_refusals_retained"])

    def test_recompute_fixed_population(self):
        self.assertEqual([v["numerator_binary32_pass"] for v in measure()["counts"]],[0,8,16,24])
