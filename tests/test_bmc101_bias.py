"""Bias conditional-current guard preserves polarity refusals."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc101_bias import ROOT,reference

class BMC101BiasTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc101-bias-891.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"eb025a1d0533ff080603cae05dbaecea038db9da728da6fee8537e02217ac873")
        r=json.loads(raw)
        self.assertEqual((r["tested"],r["passes"],r["polarity_refusals"]),(17,17,5))
        self.assertTrue(all(q["exact_5v_bias_capsule_terminal_v"]<0 for q in r["summary"]))
        for q in r["summary"]:
            self.assertAlmostEqual(reference(q["rail_v"],q["max_nonnegative_sink_a"])[1],0,places=10)
        self.assertFalse(r["actual_capsule_current_or_acoustic_response_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
