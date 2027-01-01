"""Retain DC refusals while locating the candidate output compression."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc066_candidate_headroom import ROOT,PREVIOUS,TL072_SHA

class BMC066CandidateHeadroomTests(TestCase):
    def test_isolation(self):
        raw=(ROOT/"database/source-revision-audits/bmc066-candidate-headroom-885.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"3f39cfec37c07a0fb5c9c4a91d611dd770d17961443814cb6c2c6a28c262883a")
        r=json.loads(raw)
        self.assertEqual(r["previous_receipt_sha256"],sha256(PREVIOUS.read_bytes()).hexdigest())
        self.assertEqual(r["candidate_model_sha256"],TL072_SHA)
        self.assertEqual((r["original_numeric_refusals"],r["original_rail_refusals"],r["isolation_passes"]),(10,6,10))
        self.assertEqual(r["original_limit_v"],.01)
        self.assertTrue(all(q["original_limit_error_v"]>.01 and q["buffer_error_v"]>.7 and q["original_input_error_v"]<30e-6 and q["isolated_replay_error_v"]<=1e-6 for q in r["rows"]))
        self.assertFalse(r["physical_headroom_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
