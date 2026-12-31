import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_bus_driver_vendor import vendor_deck,TL074_SHA

ROOT=Path(__file__).resolve().parents[1]

class BusDriverVendorTests(TestCase):
    def test_exact_signal_model_seams_and_open_bus(self):
        d=vendor_deck("MODEL",(True,False),False,0,1000,12)
        self.assertIn("XU1 incv cvfront vplus vminus raw1 TL074",d)
        self.assertIn("XU2 incv cvbusbuffer vplus vminus raw2 TL074",d)
        self.assertIn("XU3 ingate gatefront vplus vminus raw3 TL074",d)
        self.assertIn("XU4 ingate gatebusbuffer vplus vminus raw4 TL074",d)
        self.assertNotIn("VSWCV",d)
        self.assertIn("RL2 buscv 0 22000",d)
        self.assertEqual(d.count("MODEL"),1)

    def test_actual_original_refusal_and_finite_model_not_ideal(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-bus-driver-vendor-247.json").read_text())
        self.assertEqual(r["TL074_SHA"],TL074_SHA)
        self.assertEqual(r["original_attempt"]["status"],"refused")
        self.assertTrue(any("MIF-ERROR" in v and "poly" in v for v in r["original_attempt"]["diagnostics"]))
        self.assertTrue(any("not parsed" in v for v in r["original_attempt"]["diagnostics"]))
        self.assertEqual((r["basis_cases"],r["AC_output_observations"]),(64,2688))
        active=[v for v in r["results"] if v["active"]];idle=[v for v in r["results"] if not v["active"]]
        self.assertEqual((len(active),len(idle)),(80,304))
        self.assertTrue(all(not v["matches_ideal"] for v in active))
        self.assertTrue(all(v["matches_ideal"] for v in idle))
        self.assertLess(max(v["max_gain_error_db"] for v in active),.000279)
        self.assertGreater(max(v["max_phase_error_deg"] for v in active),.69)
        self.assertFalse(r["actual_vendor_model_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        self.assertEqual(r["physical_fidelity"],"not_run")
