import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_adder_led_curve import at_y,extract,LED_SHA

ROOT=Path(__file__).resolve().parents[1]

class AdderLEDCurveTests(TestCase):
    def test_interpolate_only_inside_observed_graph(self):
        points=[(1.,4.),(2.,2.),(3.,1.)]
        self.assertEqual(at_y(points,3.),1.5)
        with self.assertRaises(ValueError):at_y(points,5.)
        with self.assertRaises(ValueError):at_y(points,0.)
        with self.assertRaisesRegex(ValueError,"exact reviewed"):extract(__file__)
    def test_exact_manufacturer_graph_receipt_preserves_uncertainty(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-adder-led-curve-220.json").read_text())
        self.assertEqual(r["sha256"],LED_SHA)
        self.assertEqual((r["graph_page"],r["polarity_page"]),(3,1))
        self.assertEqual((r["curves"]["green"]["anode_pin"],r["curves"]["green"]["cathode_pin"]),(2,1))
        self.assertEqual((r["curves"]["yellow"]["anode_pin"],r["curves"]["yellow"]["cathode_pin"]),(1,2))
        self.assertEqual(sum(len(v["sampled_points"]) for v in r["curves"].values()),13)
        for v in r["curves"].values():
            self.assertEqual(v["temperature_c"],25)
            for row in v["sampled_points"]:
                lo,hi=row["graphical_reading_interval_v"]
                self.assertLess(lo,row["typical_graph_v"]);self.assertLess(row["typical_graph_v"],hi)
            twenty=next(p for p in v["sampled_points"] if p["current_mA"]==20)
            self.assertLess(abs(twenty["typical_graph_v"]-v["table_typical_v_at_20mA"]),.1)
        self.assertFalse(r["vendor_spice_model_verified"])
        self.assertFalse(r["reverse_current_verified"])
        self.assertFalse(r["dynamic_capacitance_verified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
