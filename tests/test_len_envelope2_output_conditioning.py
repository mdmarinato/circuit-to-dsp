"""Actual synthetic gain conditioning preserves original high-gain refusals."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_envelope2_output_conditioning import ROOT,PRIOR_SHA,GAINS

class LenEnvelope2OutputConditioningTests(TestCase):
    def test_conditioning_sweep(self):
        raw=(ROOT/"database/source-revision-audits/len-envelope2-output-conditioning-460.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"9e9881538d2a3dc7f522fa380bb495b09f10e08b757a4d2f0669c486b8ef9a86")
        r=json.loads(raw)
        self.assertEqual(r["prior_refusal_sha256"],PRIOR_SHA)
        self.assertEqual(r["observations"],960)
        self.assertEqual([sum(v["pass"] for v in r["rows"] if v["synthetic_gain"]==g) for g in GAINS],[6,6,6,0,0])
        self.assertTrue(r["prior_refusals_reproduced"])
        self.assertFalse(r["installed_parts_verified"])
        self.assertFalse(r["TL072_model_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
