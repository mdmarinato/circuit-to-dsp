import json
from pathlib import Path
from unittest import TestCase
import numpy as np
from circuit2dsp.len_adder_fit import sections,joint_source,RATES
from scripts.check_len_adder_fit import evaluate

ROOT=Path(__file__).resolve().parents[1]
FITS=json.loads((ROOT/"database/source-revision-audits/len-adder-fit-204.json").read_text())["results"]
ROWS=[v for v in FITS if v["rail_v"]==12 and v["denominator_order"]==3]

class AdderDiscreteTests(TestCase):
    def test_bilinear_sections_match_fitted_polynomial(self):
        for rate in RATES:
            f=np.array([125,500,1000,5000,10000])
            z=np.exp(-2j*np.pi*f/rate)
            mapped=rate/np.pi*np.tan(np.pi*f/rate)
            for row in ROWS:
                target=evaluate(row["fit"],mapped)
                h=np.ones(len(f),dtype=complex)
                for b,a in sections(row["fit"],rate):
                    h*=np.polynomial.polynomial.polyval(z,b)/np.polynomial.polynomial.polyval(z,a)
                np.testing.assert_allclose(h,target,rtol=1e-12,atol=1e-12)
    def test_mask_and_topology_scope(self):
        src=joint_source(ROWS,192000,(True,False,True,False,True,False))
        self.assertIn("val u2 = 0.0;",src)
        self.assertIn("val u3 = x3;",src)
        self.assertIn("return (y1 + y2 + y3, y4 + y5 + y6);",src)
        with self.assertRaises(ValueError):joint_source(ROWS,44100)
        with self.assertRaises(ValueError):joint_source(ROWS,192000,(True,)*5)
        with self.assertRaises(ValueError):sections({"status":"unstable_or_order_loss"},192000)
    def test_actual_generated_receipt_preserves_refusals(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-adder-discrete-206.json").read_text())
        self.assertEqual((len(r["observations"]),len(r["implementation"])),(360,8))
        self.assertEqual(r["nyquist_refusals"],[{"rate":48000,"frequency_hz":30000},{"rate":48000,"frequency_hz":40000}])
        for v in r["implementation"]:
            self.assertEqual(v["JS_cross_bus"],0)
            self.assertEqual(v["native_cross_bus"],0)
        self.assertEqual(sum(v["mapped"].get("native_pass",False) for v in r["observations"]),300)
        self.assertEqual(sum(v["nominal"].get("native_pass",False) for v in r["observations"]),228)
        self.assertEqual(sum(v["mapped"].get("JS_pass",False) for v in r["observations"]),300)
        self.assertFalse(r["whole_circuit_DSP_qualified"])
