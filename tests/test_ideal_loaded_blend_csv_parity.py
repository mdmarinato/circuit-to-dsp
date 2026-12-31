"""Actual numerical JS/native parity, not a real-browser interaction claim."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_ideal_loaded_blend_csv_parity import ROOT

class IdealLoadedBlendCSVParityTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/ideal-loaded-blend-csv-parity-668.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"c9656d0e7013d3e72325d1b377ec1ede4ce7df13a32d7954f43ca011e484277b")
        r=json.loads(raw)
        self.assertEqual((r["profiles"],r["passes"],r["scalars_per_host"]),(4,4,76800))
        self.assertTrue(all(x["native_JS_max_delta"]<1e-8 for x in r["rows"]))
        self.assertFalse(r["actual_browser_interaction_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
