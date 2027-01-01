"""Conditional forward graph refuses unsupported load lines."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc101_envelope_diode import ROOT,GRAPH

class BMC101EnvelopeDiodeTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc101-envelope-diode-905.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"c18a3e83b522cfc0601b0ba06bdb54cef30ef8d40f5f1c299aaec4030c52c2eb")
        r=json.loads(raw)
        self.assertEqual((r["tested"],r["passes"],r["no_unique_graph_segment_refusals"]),(20,20,40))
        self.assertEqual(r["manufacturer_graph_receipt_sha256"],GRAPH)
        self.assertEqual((r["voltage_limit_v"],r["current_limit_a"]),(1e-8,1e-12))
        self.assertFalse(r["actual_amp_output_impedance_or_diode_charging_and_leakage_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
