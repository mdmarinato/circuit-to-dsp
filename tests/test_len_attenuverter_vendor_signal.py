import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_attenuverter_vendor_signal import vendor_deck

ROOT=Path(__file__).resolve().parents[1]

class AttenuverterVendorSignalTests(TestCase):
    def test_exact_signal_macro_pin_order_and_scope(self):
        d=vendor_deck("MODEL",(True,True,False),(.1,.9),1,12)
        self.assertIn("XA1 gain1 sum1a vplus vminus a1 TL074",d)
        self.assertIn("XD2 0 sum2d vplus vminus d2 TL074",d)
        self.assertIn("VNOUT1 norm1 out1 0",d)
        self.assertIn("VPLUS5 refp 0 DC 5",d)
        self.assertNotIn("EA1",d)
        self.assertNotIn("LED",d)
        with self.assertRaises(ValueError):vendor_deck("MODEL",(True,True,False),(.1,.9),1,18)
    def test_actual_finite_macro_refuses_ideal_gate_and_preserves_idle(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-attenuverter-vendor-signal-232.json").read_text())
        self.assertEqual((r["basis_cases"],r["AC_output_observations"]),(96,1344))
        self.assertEqual(r["original_vendor_status"],"original_execution_refused")
        self.assertEqual(len(r["results"]),192)
        active=[v for v in r["results"] if v["active"]]
        idle=[v for v in r["results"] if not v["active"]]
        self.assertEqual((len(active),len(idle)),(66,126))
        self.assertTrue(all(not v["matches_ideal"] for v in active))
        self.assertTrue(all(v["matches_ideal"] for v in idle))
        self.assertTrue(all(len(v["measured_AC_v"])==7 for v in r["results"]))
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        self.assertFalse(r["actual_vendor_model_qualified"])
