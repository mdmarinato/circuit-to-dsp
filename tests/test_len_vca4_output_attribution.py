"""Exact prior output refusals and finite normal input attribution."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_vca4_output_attribution import ROOT,PRIOR_SHA

class LenVCA4OutputAttributionTests(TestCase):
    def test_exact_prior_replay_and_refusals(self):
        raw=(ROOT/"database/source-revision-audits/len-vca4-output-attribution-487.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"7e41d9fb420479367bd203c9730fedfef2ad2fc27d2f9544fdaa2a116205eb6a")
        r=json.loads(raw)
        self.assertEqual(r["prior_receipt_sha256"],PRIOR_SHA)
        self.assertEqual(r["max_original_output_replay_error_v"],0)
        self.assertEqual(len(r["rows"]),34)
        idle=[v for v in r["rows"] if v["original_zero_target"]]
        self.assertEqual(len(idle),12)
        self.assertTrue(all(v["jack_KCL_residual_v"]<1e-20 for v in idle))
        self.assertTrue(all(v["finite_normal_input_contribution_magnitude_v"]>1e-9 for v in idle))
        self.assertTrue(all(not v["original_pass"] for v in r["rows"]))
        self.assertFalse(r["whole_circuit_DSP_qualified"])
