"""Output bias warning under imposed negative rectified waveform."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc082_output_coupling import ROOT
class BMC082CouplingTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc082-output-coupling-974.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"4f2e21cde58bd3eae52b6423dd75e2ed6bbc3c662b51a58705a596193f59e736")
        r=json.loads(raw)
        self.assertEqual((r["passes"],len(r["rows"]),r["negative_drawn_polarity_observed_count"]),(8,8,8))
        self.assertTrue(all(q["tail_mean_cap_voltage_v"]<0 for q in r["rows"]))
        self.assertFalse(r["actual_capacitor_polarity_bias_and_safety_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
