"""Passive threshold, not comparator qualification."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc101_gate_threshold import ROOT,reference

class BMC101GateThresholdTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc101-gate-threshold-895.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"537d23c3c19e5324a34f8413d4e7280cab72dfd14352e60d7ca967f8a410c33e")
        r=json.loads(raw)
        self.assertEqual((len(r["rows"]),r["passes"]),(36,36))
        self.assertEqual(r["unloaded_endpoint_ratio"],1/11)
        self.assertAlmostEqual(reference(12.,1.,None),12/11)
        self.assertLess(reference(12.,1.,100000.),12/11)
        self.assertFalse(r["actual_TL074_comparator_or_pot_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
