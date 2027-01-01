"""Imposed diode branch states do not certify V2164 gain."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_super_svfs_control_boundary import ROOT,reference,deck

class SuperSVFsControlBoundaryTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-svfs-control-boundary-620.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"73facf24f2db8bad3db481878721df4ed6f164a35fb4f49dde07d814f011963f")
        r=json.loads(raw)
        self.assertEqual((r["cases"],r["conditional_linear_passes"],r["passes"]),(27,27,24))
        self.assertEqual(sum(x["nominal_gain_range_exceeded"]for x in r["rows"]),3)
        self.assertGreater(r["wrong_feedback_error_V"],1.79)
        self.assertFalse(r["actual_1N4148WS_D6_D8_control_load_and_V2164_gain_law_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_conditional_clamp(self):
        self.assertEqual(reference(0,60e-6),("D6_imposed",(0,0,0,-.65,0)))
        state,v=reference(60e-6,-60e-6)
        self.assertEqual(state,"D8_imposed")
        self.assertAlmostEqual(v[-1],3.6)
        self.assertIn("VforceD8 ampB control 0.65",deck("MODEL",60e-6,-60e-6,5000))
