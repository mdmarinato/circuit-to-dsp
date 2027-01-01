"""Actual Vult host receipt for binary forced words, no comparator model claim."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc059_mix_vult import ROOT
class BMC059VultTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc059-mix-vult-953.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"44b496dbaa0db581156cbd768f7d8296d565a4ebd486ac6c8d3aadf07c0fc259")
        r=json.loads(raw)
        self.assertEqual((r["js_passes"],r["native_passes"],r["unique_state_words_per_scenario"],r["scalar_comparisons_per_host"]),(2,2,128,12288))
        self.assertTrue(all(q["js_spice_error_v"]<=r["js_limit_v"]and q["native_spice_error_v"]<=r["native_limit_v"]for q in r["rows"]))
        self.assertFalse(r["actual_comparator_decisions_and_dynamics_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
