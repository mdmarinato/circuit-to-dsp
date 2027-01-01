"""Separate perturbation success from original nonlinear trace refusals."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc109_linearized_pair_replay import ROOT
class BMC109LinearizedReplayTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc109-linearized-pair-replay-1016.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"26c102bdaa2409a82a3e5d40662916884bbe60a86459f32df74d73d678f98102")
        r=json.loads(raw)
        self.assertEqual((len(r["rows"]),r["perturbation_passes"],r["original_nonlinear_refusals_retained"]),(6,6,2))
        self.assertFalse(r["actual_transistor_dynamics_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
