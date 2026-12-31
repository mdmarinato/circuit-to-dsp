import json
from unittest import TestCase
import numpy as np
from scripts.check_scoped_bus_driver_runner import ROOT,TONES,LIMITS,IDLE_LIMIT,OUT_PROBES,stimulus,TAIL
from scripts.check_scoped_bus_driver_portability import witness_bank,key
from scripts.check_scoped_bus_driver_simultaneous import TONES as PRIOR
class ScopedBusDriverRunnerEvidenceTests(TestCase):
    def test_actual_file_runner_receipt_exact_complete_disjoint(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-bus-driver-scoped-runner-335.json").read_text());w=witness_bank()
        self.assertFalse({f for fs in TONES for f in fs}&{f for fs in PRIOR for f in fs})
        self.assertEqual(len(r["hosts"]),32);self.assertEqual({key(v) for v in r["hosts"]},set(w))
        for h in r["hosts"]:
            self.assertEqual(h["host_identity"],w[key(h)]["original_identity"]);self.assertEqual(h["latency_samples"],64)
            for k in ("input_sha256","output_sha256"):self.assertRegex(h[k],r"^[a-f0-9]{64}$")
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
        x=stimulus();self.assertLessEqual(float(np.max(abs(x))),.04+1e-12);self.assertTrue(np.all(x[-TAIL:]==0))
