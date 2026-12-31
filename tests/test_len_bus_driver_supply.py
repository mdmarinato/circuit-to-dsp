import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_bus_driver_supply import deck,quiescent_control,TI_PDF_SHA

ROOT=Path(__file__).resolve().parents[1]

class BusDriverSupplyTests(TestCase):
    def test_explicit_DC_rail_caps_and_no_diode_replacement(self):
        d=deck("MODEL",(True,True),True,1000,12,(5.,5.))
        self.assertIn("C1 vplus 0 10u",d)
        self.assertIn("C2 0 vminus 10u",d)
        self.assertIn("C3 vplus 0 100n",d)
        self.assertIn("C4 0 vminus 100n",d)
        self.assertTrue(any(v.startswith("Vinput0") and v.endswith("DC 5") for v in d))
        self.assertIn("VP vplus 0 12",d)
        self.assertFalse(any(v.startswith("D1 ") or v.startswith("D2 ") for v in d))
        self.assertIn("XU1 0 out1 vplus vminus out1 TL074",quiescent_control("MODEL",1))

    def test_actual_macro_current_refuses_datasheet_screen_and_no_drop_inference(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-bus-driver-supply-254.json").read_text())
        self.assertEqual(r["TL074_datasheet_sha256"],TI_PDF_SHA)
        self.assertEqual((r["cases"],r["observed"]),(128,128))
        self.assertTrue(all(v["positive_within_graph"] and v["negative_within_graph"] and v["diode_drop_v"] is None for v in r["results"]))
        for v in r["quiescent_control"]:
            self.assertEqual(v["observation"]["status"],"observed")
            self.assertGreater(v["positive_current_per_instance_a"],.014)
            self.assertGreater(v["negative_current_per_instance_a"],.014)
            self.assertLess(v["max_abs_output_v"],.000012)
            self.assertFalse(v["within_no_load_datasheet_current_screen"])
        self.assertFalse(r["diode_drop_inferred"])
        self.assertFalse(r["actual_power_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        self.assertEqual(r["physical_fidelity"],"not_run")
