"""Independent PWL holdout for the limited matched ideal profile."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_ideal_balanced_coupling_holdout import ROOT,fixture

class BalancedCouplingHoldoutTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/ideal-balanced-coupling-holdout-679.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"77325e0efe9fbdd0b33dee9629465c188b8ac21ca9dc3ee20c9cc1fcf2fa5920")
        r=json.loads(raw)
        self.assertEqual((r["cases"],r["passes"],r["scalar_comparisons_per_host"]),(2,2,96000))
        self.assertEqual(r["input_sha256"],sha256(fixture().astype("<f8").tobytes()).hexdigest())
        self.assertFalse(r["actual_fitted_device_and_full_hardware_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
