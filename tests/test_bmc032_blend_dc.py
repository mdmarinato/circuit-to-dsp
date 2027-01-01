"""Original loaded blend ratio and polarity branch."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc032_blend_dc import ROOT,reference,LIMIT

class BMC032BlendTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc032-blend-dc-861.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"3643bee80f28a0f3f435f1b3b30ffab589e694e1a263887c2b5e8a4e36a07e98")
        r=json.loads(raw)
        self.assertEqual((r["passes"],len(r["rows"])),(80,80))
        self.assertLessEqual(max(q["error_v"]for q in r["rows"]),LIMIT)
        self.assertAlmostEqual(r["ideal_unloaded_endpoint_gain_magnitude"],2.2/3)
        self.assertGreater(r["wrong_200k_feedback_error_v"],.09)
        self.assertFalse(r["actual_pot_curve_and_switch_or_filter_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_blend_grounded_wiper_endpoints(self):
        self.assertAlmostEqual(reference(False,0.,0.,1.,10000.)[2],-2.2/3)
        self.assertAlmostEqual(reference(False,1.,1.,0.,10000.)[2],-2.2/3)
        self.assertEqual(reference(True,.5,1.,1.,10000.)[2],0.)
