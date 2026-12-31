import itertools
import json
from pathlib import Path
from unittest import TestCase
import numpy as np
from scripts.check_len_attenuverter_host import js_render,harness,N,FACTOR,FREQS,FRACTIONS
from scripts.check_oversampled_host_fidelity import DELAY,partition

ROOT=Path(__file__).resolve().parents[1]

class AttenuverterHostTests(TestCase):
    def test_independent_wire_causality_and_partition(self):
        x=np.zeros((N,2));x[0,1]=1
        w=js_render("",x,wire=True)
        self.assertEqual(w.shape,(N,2))
        np.testing.assert_array_equal(w[:,0],w[:,1])
        np.testing.assert_array_equal(w,js_render("",x,partition(N),wire=True))
        self.assertEqual(np.argmax(abs(w[:,0])),DELAY)
        self.assertIn("Circuit_route(ctx,float(in[0]),float(in[1]))",harness())

    def test_actual_compiled_population_and_residual_refusals(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-attenuverter-causal-host-240.json").read_text())
        self.assertEqual((r["base_rate"],r["factor"],r["impulse_samples"]),(48000,FACTOR,N))
        self.assertFalse(r["smoke_only"])
        self.assertEqual(len(r["hosts"]),48)
        expected=set(itertools.product((12,15),itertools.product((False,True),repeat=3),FRACTIONS,(1,2),(1,2),FREQS))
        self.assertEqual({(v["rail_v"],tuple(v["mask"]),tuple(v["gain_fraction"]),v["driver"],v["output"],v["hz"]) for v in r["observations"]},expected)
        for host in r["hosts"]:
            self.assertEqual(host["extra_latency_samples"],64)
            self.assertEqual(host["JS_partition_peak"],0)
            self.assertLess(host["wire_peak"],1e-14)
            self.assertLess(host["JS_native_impulse_peak"],1e-7)
            self.assertEqual(len(host["identities"]["generated_cpp_sha256"]),64)
        active=[v for v in r["observations"] if v["active"]]
        idle=[v for v in r["observations"] if not v["active"]]
        self.assertEqual((len(active),len(idle)),(528,1008))
        for key in ("JS_absolute","native_absolute","JS_wire_relative","native_wire_relative"):
            bad=[v for v in active if not v[key]["pass"]]
            self.assertEqual(len(bad),2)
            self.assertEqual({v["rail_v"] for v in bad},{12,15})
            for v in bad:
                self.assertEqual((v["mask"],v["gain_fraction"],v["driver"],v["output"],v["hz"]),([True,False,False],[.1,.9],1,2,20000))
                self.assertGreater(v[key]["error_db_deg"][1],r["limits_db_deg"][1])
        self.assertTrue(all(v["JS_pass"] and v["native_pass"] for v in idle))
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        self.assertFalse(r["actual_reference_qualified"])
        self.assertEqual(r["physical_fidelity"],"not_run")
