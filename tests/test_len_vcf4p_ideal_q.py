"""Conditional linear pole/AC test preserves unstable-case refusals."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_vcf4p_ideal_q import ROOT,GMS,pole_max


class LenVCF4PIdealQTests(TestCase):
    def test_conditional_stability_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-vcf4p-ideal-q-530.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"bee1527a5c6d043296fa692a721fcc1f74470e89231ce0ee1f6dd4b2822dfcc5")
        r=json.loads(raw)
        self.assertEqual((r["stable_case_count"],r["unstable_conditional_refusals"],r["observations"],r["passes"]),(15,9,600,600))
        self.assertEqual({round(v["forced_Q_current_A"]*1e6)for v in r["cases"]if not v["conditional_stable"]},{250,300,500})
        self.assertTrue(all(not v["AC_observation_requested"]for v in r["cases"]if not v["conditional_stable"]))
        self.assertTrue(all(226e-6<x<228e-6 for x in r["conditional_pole_crossings_A"]))
        self.assertGreater(r["wrong_Q_feedback_polarity_max_complex_difference"],.024)
        self.assertFalse(r["actual_oscillation_frequency_measured"])
        self.assertFalse(r["actual_SSI2140_model"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_independent_sign_crossing(self):
        for gm in GMS:
            self.assertLess(pole_max(gm,222e-6),0)
            self.assertGreater(pole_max(gm,250e-6),0)
