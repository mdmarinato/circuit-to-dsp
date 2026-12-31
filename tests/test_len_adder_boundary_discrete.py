import json
from pathlib import Path
from unittest import TestCase
import numpy as np
from scripts.check_len_adder_boundary_discrete import combined_source,load_sections,BOUNDARIES,LOADS,RATES
from scripts.check_len_adder_load_stability import load_transfer
from scripts.check_len_adder_proper_combined import evaluate_load

ROOT=Path(__file__).resolve().parents[1]
AUDITS=ROOT/"database/source-revision-audits"
POP=[v for v in json.loads((AUDITS/"len-adder-fit-204.json").read_text())["results"] if v["rail_v"]==12 and v["denominator_order"]==3]
Z=[v["fit"] for v in json.loads((AUDITS/"len-adder-proper-impedance-217.json").read_text())["results"]
   if v["rail_v"]==12 and v["order"]==4 and v["qualified_for_discrete_study"]]

class AdderBoundaryDiscreteTests(TestCase):
    def test_sections_match_the_separate_mapped_proper_transfer(self):
        f=np.array([125,500,1000,5000,10000])
        for rate in RATES:
            w=np.exp(-2j*np.pi*f/rate)
            mapped=rate/np.pi*np.tan(np.pi*f/rate)
            for _,l1,l2 in BOUNDARIES:
                for side,load in enumerate((l1,l2)):
                    h=np.ones(len(f),dtype=complex)
                    for b,a in load_sections(Z[side],LOADS[side],load,rate):
                        h*=np.polynomial.polynomial.polyval(w,b)/np.polynomial.polynomial.polyval(w,a)
                    expected=evaluate_load(load_transfer(Z[side],LOADS[side],load),mapped)
                    np.testing.assert_allclose(h,expected,atol=1e-11,rtol=1e-11)
        self.assertEqual(load_sections(Z[0],LOADS[0],LOADS[0],192000),())
    def test_exact_boundary_and_mask_guard(self):
        src=combined_source(POP,Z,192000,BOUNDARIES[0],(True,False,True,True,True,True))
        self.assertIn("val u2 = 0.0;",src)
        self.assertIn("val bus1 = y1 + y2 + y3;",src)
        self.assertIn("mem port1s1a;",src)
        self.assertNotIn("mem port2s1a;",src)
        with self.assertRaises(ValueError):combined_source(POP,Z,192000,(470,5600,8200))
    def test_real_compiled_receipt_retains_nominal_refusals(self):
        r=json.loads((AUDITS/"len-adder-boundary-discrete-219.json").read_text())
        self.assertEqual((len(r["observations"]),len(r["implementation"])),(1080,24))
        for rate,nominal,mapped in ((48000,144,180),(96000,144,216),(192000,180,252),(384000,216,252)):
            rows=[v for v in r["observations"] if v["rate"]==rate]
            for k,n in (("nominal",nominal),("mapped",mapped)):
                self.assertEqual(sum(v[k].get("JS_pass",False) for v in rows),n)
                self.assertEqual(sum(v[k].get("native_pass",False) for v in rows),n)
        self.assertTrue(all(v["JS_cross_bus"]==v["native_cross_bus"]==0 for v in r["implementation"]))
        self.assertFalse(r["whole_circuit_DSP_qualified"])
