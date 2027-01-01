"""Stable-domain finite gain AC receipt, including internal probes."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc106_finite_ac import ROOT,reference
class BMC106FiniteACTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc106-finite-ac-983.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"601da2a82862afb0c5f1e47c656598c46bcc3733771b7ebe6f8b9f030029f52a")
        r=json.loads(raw)
        self.assertEqual((len(r["rows"]),r["passes"]),(210,210))
        self.assertEqual(r["original_ideal_marginal_and_unstable_refusals_retained"],31)
        for q in r["rows"]:
            w=reference(q["electrical_profile"],q["load_ohm"],q["frequency_hz"])
            self.assertLessEqual(max(abs(complex(*a)-b)for a,b in zip(q["actual"],w)),r["limit_v_per_v"])
        self.assertFalse(r["actual_TL064_LED_and_power_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
