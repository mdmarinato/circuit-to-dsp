"""Original output-divider variants retain forced-swing scope."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc030_output_dividers import ROOT,reference,deck,LIMIT

class BMC030OutputDividerTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc030-output-dividers-854.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"467bca21142fa28e5f4bdceaa1afac7931884a0c1f0a0288332fea4fb1700871")
        r=json.loads(raw)
        self.assertEqual((r["passes"],len(r["rows"])),(72,72))
        self.assertLessEqual(max(q["error_v"]for q in r["rows"]),LIMIT)
        self.assertEqual(r["unloaded_square_at_forced_rail_peak_v"],[12*1000/2200,6.])
        self.assertGreater(r["missing_15V_resistor_option_error_v"],.8)
        self.assertTrue(r["LED_current_loading_not_qualified"])
        self.assertFalse(r["actual_comparator_saturation_and_physical_output_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_gate_open_and_resistor_variant(self):
        self.assertEqual(reference(12.,-12.,10000.,.6)[1],0.)
        self.assertIn("Rsqseries sqamp sq 1500",deck(15.,15.,10000.,.6))
        self.assertIn("Rsqseries sqamp sq 1200",deck(12.,12.,10000.,.6))
