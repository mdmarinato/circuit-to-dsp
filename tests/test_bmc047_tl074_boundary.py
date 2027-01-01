"""Single visible template candidate-model refusals do not certify four channels."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc047_tl074_boundary import ROOT

class BMC047TL074BoundaryTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc047-tl074-boundary-675.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"eaa6e5bdbde84ffee51acdf17e8c277220c37622e4c9a8aa64a3b338dd87e7da")
        r=json.loads(raw)
        self.assertEqual((r["cases"],r["passes"],r["observation_passes"]),(576,552,2856))
        self.assertEqual((r["null_cases"],r["null_passes"]),(192,192))
        self.assertEqual({v["frequency_Hz"]for v in r["rows"]if not v["pass"]},{20000})
        self.assertFalse(r["actual_TL074_grade_input_taper_capacitor_bias_connector_and_phantom_tolerance_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
