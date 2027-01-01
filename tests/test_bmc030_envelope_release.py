"""Original RC release endpoints and initialized transient evidence."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc030_envelope_release import ROOT,tau,LIMIT

class BMC030EnvelopeReleaseTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc030-envelope-release-855.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"c5afc444ea270f938520712a31c524d2e846efca3b82ff901f0446ea9ce1b6ab")
        r=json.loads(raw)
        self.assertEqual((r["passes"],len(r["rows"]),r["frames_per_case"]),(30,30,4096))
        self.assertLessEqual(max(q["max_error_v"]for q in r["rows"]),LIMIT)
        self.assertGreater(r["wrong_minimum_resistor_error_v"],.69)
        self.assertTrue(r["input_diode_forced_open"])
        self.assertFalse(r["actual_diode_leakage_capacitor_and_buffer_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_release_endpoints(self):
        self.assertAlmostEqual(tau(0.),.001)
        self.assertAlmostEqual(tau(1.),5.001)
