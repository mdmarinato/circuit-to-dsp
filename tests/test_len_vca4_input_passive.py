"""Actual isolated original input resistor and snubber, not SSI2164 model."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_vca4_input_passive import ROOT,FREQS,SOURCES,TERMINATIONS

class LenVCA4InputPassiveTests(TestCase):
    def test_pinned_actual_input_passive_population(self):
        raw=(ROOT/"database/source-revision-audits/len-vca4-input-passive-493.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"6cf7d19c36b11fbf9d90d4b8a772d8dcdb1df8ec5baf7b2315d4b8ea6f130516")
        d=json.loads(raw)
        self.assertEqual(len(d["rows"]),len(SOURCES)*len(TERMINATIONS))
        self.assertEqual(d["observations"],168)
        self.assertEqual(d["frequencies_hz"],list(FREQS))
        self.assertTrue(all(v["pass"] for v in d["rows"]))
        self.assertTrue(d["negative_control"]["refused"])
        self.assertFalse(d["actual_SSI2164_input_impedance_qualified"])
        self.assertFalse(d["actual_SSI2164_gain_qualified"])
        self.assertFalse(d["whole_circuit_DSP_qualified"])
