import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_adder_led_dc import deck

ROOT=Path(__file__).resolve().parents[1]

class AdderLEDConstrainedDCTests(TestCase):
    def test_explicit_voltage_constraint_is_not_a_diode(self):
        p=deck("TL072 model",12,5.,1.942)
        self.assertIn("XU3 in inv vplus vminus raw TL072",p)
        self.assertIn("R21 inv 0 1k",p)
        self.assertTrue(any(v.startswith("VLED raw inv ") for v in p))
        self.assertEqual(p[-2:],[".op",".end"])
        with self.assertRaises(ValueError):deck("model",12,5.,-1.942)
        with self.assertRaises(ValueError):deck("model",12,0.,1.942)
    def test_actual_imposed_point_current_refusals_are_retained(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-adder-led-dc-222.json").read_text())
        self.assertEqual((r["total_cases"],r["observed_cases"],r["consistent_chart_current"]),(72,72,60))
        for v in r["results"]:
            should_pass=not(v["rail_v"]==12 and abs(v["signal_v"])>=10)
            self.assertEqual(v["consistent_chart_current"],should_pass)
            self.assertEqual(v["observation"]["status"],"observed")
            self.assertAlmostEqual(v["observation"]["values"]["raw"]-v["observation"]["values"]["inv"],
                                   v["imposed_forward_drop_v"]*(1 if v["signal_v"]>0 else -1),places=8)
        self.assertFalse(r["actual_LED_model_qualified"])
        self.assertFalse(r["original_vendor_model_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
