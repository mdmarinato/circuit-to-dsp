import json
from itertools import product
from unittest import TestCase
import numpy as np
from scripts.check_scoped_attenuverter_simultaneous import ROOT,TONES,SETTLE,WINDOW,stimulus,LIMITS,IDLE_LIMIT
from scripts.check_scoped_attenuverter_portability import witness_bank,profile_key

class ScopedAttenuverterSimultaneousTests(TestCase):
    def test_exact_coherent_input_bound(self):
        x=stimulus();self.assertEqual(x.shape,(SETTLE+WINDOW,2))
        self.assertLessEqual(float(np.max(abs(x))),.05+1e-12)
        self.assertTrue(np.array_equal(x,stimulus()))
        self.assertEqual(len({f for fs in TONES for f in fs}),4)

    def test_complete_actual_observations_and_witnesses(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-attenuverter-scoped-simultaneous-316.json").read_text())
        self.assertEqual(r["latency_samples"],64);self.assertFalse(r["whole_circuit_DSP_qualified"])
        self.assertFalse(r["actual_reference_qualified"]);self.assertEqual(r["physical_fidelity"],"not_run")
        witnesses=witness_bank()
        self.assertEqual(len(r["hosts"]),48)
        for h in r["hosts"]:
            expected=witnesses[profile_key(h)]
            self.assertEqual(h["identity"],expected["original_identity"])
            self.assertEqual(h["basis_witness"]["trace_witness"],expected["trace_witness"])
        for h in witnesses:
            rows=[v for v in r["observations"] if profile_key(v)==h]
            self.assertEqual(len(rows),8)
            self.assertEqual({(v["driver"],v["output"],v["hz"]) for v in rows},
                             {(d,j,f) for d,j in product((1,2),repeat=2) for f in TONES[d-1]})
        active=[v for v in r["observations"] if v["active"]];idle=[v for v in r["observations"] if not v["active"]]
        self.assertEqual((len(active),len(idle)),(132,252))
        self.assertTrue(all(v["pass"] and v["db"]<=LIMITS[0] and v["deg"]<=LIMITS[1] for v in active))
        self.assertTrue(all(v["pass"] and v["idle_v_per_unit"]<=IDLE_LIMIT for v in idle))
