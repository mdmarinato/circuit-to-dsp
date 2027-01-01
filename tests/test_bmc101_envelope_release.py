"""Conditional forced-open release receipt."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc101_envelope_release import ROOT,tau

class BMC101EnvelopeReleaseTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc101-envelope-release-894.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"a042c4e2c4d51c14253a3c04c28094d129a3e584ace1ae6513727195b652851e")
        r=json.loads(raw)
        self.assertEqual((len(r["rows"]),r["passes"],r["frames_per_case"]),(30,30,4096))
        self.assertEqual((r["minimum_tau_s"],r["maximum_tau_s"]),(tau(0),tau(1)))
        self.assertGreater(r["wrong_minimum_resistor_error_v"],.6)
        self.assertTrue(r["input_diode_forced_open"])
        self.assertFalse(r["actual_diode_leakage_capacitor_and_buffer_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
