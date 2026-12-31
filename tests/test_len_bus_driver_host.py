import json
from pathlib import Path
from unittest import TestCase
import numpy as np
from scripts.check_len_bus_driver_host import js_render,harness,N,WIRE_ROUTES,alias_check
from scripts.check_oversampled_host_fidelity import DELAY,partition

ROOT=Path(__file__).resolve().parents[1]

class BusDriverHostTests(TestCase):
    def test_independent_wire_and_terminal_relation(self):
        x=np.zeros((N,2));x[0,0]=1.
        w=js_render("",x,wire=True)
        self.assertEqual(w.shape,(N,6))
        self.assertIn("if(wire)y={in[0],in[0],in[1],in[1],in[0],in[1]};",harness())
        np.testing.assert_array_equal(w,js_render("",x,partition(N),wire=True))
        for j,route in enumerate(WIRE_ROUTES):
            if route==0:self.assertEqual(np.argmax(abs(w[:,j])),DELAY)
            else:np.testing.assert_array_equal(w[:,j],0)
        self.assertTrue(alias_check(w,True))
        self.assertFalse(alias_check(w,False))

    def test_actual_causal_host_complete_population(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-bus-driver-host-251.json").read_text())
        self.assertEqual((r["base_rate"],r["factor"],len(r["hosts"]),len(r["results"])),(48000,8,32,1536))
        for impl in ("JS","native"):
            for method in ("absolute","wire_relative"):
                a=[v for v in r["results"] if v["implementation"]==impl and v["method"]==method and v["active"]]
                i=[v for v in r["results"] if v["implementation"]==impl and v["method"]==method and not v["active"]]
                self.assertEqual(sum(v["observed"] for v in a),1040)
                self.assertEqual(sum(v["observed"] for v in i),3952)
                self.assertTrue(all(v["observed"]==v["passed"] and not v["refusals"] for v in a+i))
        for h in r["hosts"]:
            self.assertEqual(h["delay_samples"],64)
            self.assertTrue(h["terminal_alias_or_open_zero_exact"])
            self.assertEqual(h["JS_partition_peak"],0)
            self.assertLess(h["JS_native_impulse_peak_v"],3e-8)
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        self.assertFalse(r["bus_interaction_qualified"])
        self.assertEqual(r["physical_fidelity"],"not_run")
