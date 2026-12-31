import json
from pathlib import Path
from unittest import TestCase
import numpy as np
from scripts.check_scoped_adder_runner import stimulus,TONES,SETTLE,WINDOW,BASE
ROOT=Path(__file__).resolve().parents[1]


class ScopedAdderRunnerEvidenceTests(TestCase):
    def test_independent_bounded_coherent_synthetic_inputs(self):
        x=stimulus()
        self.assertEqual(x.shape[1],6)
        self.assertLessEqual(np.max(abs(x)),.1)
        f=[v for fs in TONES for v in fs]
        t=np.arange(SETTLE,SETTLE+WINDOW)
        w=np.exp(-2j*np.pi*np.outer(np.asarray(f)/BASE,t))/WINDOW
        c=w@x[SETTLE:SETTLE+WINDOW]
        for i in range(6):
            self.assertTrue(np.all(abs(c[2*i:2*i+2,i])>.009))
            self.assertTrue(np.all(abs(np.delete(c[:,i],[2*i,2*i+1]))<1e-12))

    def test_actual_runner_all_boundaries_and_independent_tones(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-adder-scoped-runner-301.json").read_text())
        self.assertEqual(len(r["hosts"]),6)
        self.assertTrue(all(v["latency_samples"]==64 for v in r["hosts"]))
        self.assertEqual(len(r["observations"]),144)
        a=[v for v in r["observations"] if v["active"]];i=[v for v in r["observations"] if not v["active"]]
        self.assertEqual((len(a),len(i)),(72,72))
        self.assertTrue(all(v["pass"] for v in r["observations"]))
        self.assertLess(max(v["idle_v"] for v in i),1e-8)
        self.assertFalse(r["whole_circuit_DSP_qualified"])
