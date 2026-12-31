"""Hypothetical imbalance is not a component tolerance or actual hardware claim."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc047_cap_mismatch import ROOT

class BMC047CapMismatchTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc047-cap-mismatch-674.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"5c60dffe117ed80325edda8b5f1c2520da635b27422de8ac61bd8b61adefeeff")
        r=json.loads(raw)
        self.assertEqual((r["cases"],r["passes"]),(128,128))
        self.assertTrue(r["hypothetical_8uF_12uF_values_not_measured_or_claimed_tolerance"])
        self.assertGreater(r["matched_substitution_detected_V_per_V"],.03)
        self.assertFalse(r["actual_polarized_cap_bias_ESR_and_leakage_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
