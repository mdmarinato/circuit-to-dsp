import json
from unittest import TestCase
import numpy as np
from scripts.check_scoped_bus_driver_simultaneous import ROOT,TONES,LIMITS,IDLE_LIMIT,OUT_PROBES,stimulus
from scripts.check_scoped_bus_driver_portability import witness_bank,key
class ScopedBusDriverSimultaneousTests(TestCase):
    def test_exact_independent_native_observations_and_retained_refusals(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-bus-driver-scoped-simultaneous-332.json").read_text())
        w=witness_bank();self.assertEqual(len(r["hosts"]),32)
        for h in r["hosts"]:
            self.assertEqual(h["host_identity"],w[key(h)]["original_identity"])
            self.assertEqual(h["compiler_qualification"]["trace_witness"],w[key(h)]["trace_witness"])
        self.assertEqual(len(r["observations"]),768)
        for k in w:
            o=[v for v in r["observations"] if key(v)==k];self.assertEqual(len(o),24)
            self.assertEqual({(v["driver"],v["port"],v["hz"]) for v in o},{(d,p,f) for d in (0,1) for p in OUT_PROBES for f in TONES[d]})
        a=[v for v in r["observations"] if v["active"]];i=[v for v in r["observations"] if not v["active"]]
        self.assertEqual((len(a),len(i)),(160,608))
        self.assertTrue(all(v["pass"] and v["db"]<=LIMITS[0] and v["deg"]<=LIMITS[1] for v in a))
        self.assertTrue(all(v["pass"] and v["idle_v"]<=IDLE_LIMIT for v in i))
        for name in ("whole_circuit_DSP_qualified","actual_power_qualified","actual_vendor_model_qualified","bus_interaction_qualified"):
            self.assertFalse(r[name])
        self.assertEqual(r["physical_fidelity"],"not_run")
        self.assertLessEqual(float(np.max(abs(stimulus()))),.04+1e-12)
