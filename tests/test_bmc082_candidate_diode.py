"""Preserve source-domain, rail and selected segment refusals."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc082_candidate_diode import ROOT
class BMC082DiodeCandidateTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc082-candidate-diode-976.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"a8d59f0e44546dc62b2a36df7bd01540f97c1f3d40173c214564b9b7964e4ef5")
        r=json.loads(raw)
        self.assertEqual((r["tested"],r["candidate_passes"],r["graph_domain_refusals"],r["rail_refusals"],r["segment_refusals"]),(13,9,6,1,4))
        self.assertEqual(len(r["rows"]),20)
        self.assertFalse(r["native_POLY_and_physical_diode_switching_qualified"])
        self.assertTrue(r["12V_extrapolation_diagnostic"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
