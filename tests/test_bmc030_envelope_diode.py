"""Envelope diode typical graph and refusal outside measured low-current domain."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc030_envelope_diode import ROOT,candidate

class BMC030EnvelopeDiodeTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc030-envelope-diode-856.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"9cff92cf46d2189e4671a9488ec0cdd86fdb5c2b5eb49d5681def2ae9f186325")
        r=json.loads(raw)
        self.assertEqual((r["tested"],r["passes"],r["no_unique_graph_segment_refusals"]),(22,22,38))
        self.assertFalse(r["actual_amp_output_impedance_or_diode_charging_and_leakage_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        for row in r["rows"]:
            if "numeric_pass"in row:self.assertTrue(row["within_segment"])
        self.assertEqual(candidate(0.,.5,0.,[])["status"],"refused_no_unique_graph_segment")
