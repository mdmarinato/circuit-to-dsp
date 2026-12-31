import json
from itertools import product
from unittest import TestCase
import numpy as np
from scripts.check_scoped_attenuverter_runner import ROOT,TONES,SETTLE,WINDOW,TAIL,stimulus,LIMITS,IDLE_LIMIT
from scripts.check_scoped_attenuverter_portability import witness_bank,profile_key
from scripts.check_scoped_attenuverter_simultaneous import TONES as OLD_TONES

class ScopedAttenuverterRunnerEvidenceTests(TestCase):
    def test_disjoint_bounded_stimulus(self):
        x=stimulus();self.assertEqual(x.shape,(SETTLE+WINDOW+TAIL,2))
        self.assertLessEqual(float(np.max(abs(x))),.04+1e-12)
        self.assertTrue(np.all(x[-TAIL:]==0))
        self.assertFalse({f for fs in TONES for f in fs}&{f for fs in OLD_TONES for f in fs})

    def test_complete_actual_runner_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-attenuverter-scoped-runner-319.json").read_text())
        self.assertEqual(r["latency_samples"],64);self.assertFalse(r["whole_circuit_DSP_qualified"])
        self.assertFalse(r["actual_reference_qualified"]);self.assertEqual(r["physical_fidelity"],"not_run")
        witnesses=witness_bank();self.assertEqual(len(r["hosts"]),48)
        self.assertEqual({profile_key(h) for h in r["hosts"]},set(witnesses))
        for h in r["hosts"]:
            self.assertEqual(h["host_identity"],witnesses[profile_key(h)]["original_identity"])
            self.assertEqual(h["latency_samples"],64)
            for key in ("input_sha256","output_sha256"):self.assertRegex(h[key],r"^[a-f0-9]{64}$")
        self.assertEqual(len(r["observations"]),384)
        for h in witnesses:
            rows=[v for v in r["observations"] if profile_key(v)==h]
            self.assertEqual(len(rows),8)
            self.assertEqual({(v["driver"],v["output"],v["hz"]) for v in rows},
                             {(d,j,f) for d,j in product((1,2),repeat=2) for f in TONES[d-1]})
        active=[v for v in r["observations"] if v["active"]];idle=[v for v in r["observations"] if not v["active"]]
        self.assertEqual((len(active),len(idle)),(132,252))
        self.assertTrue(all(v["pass"] and v["db"]<=LIMITS[0] and v["deg"]<=LIMITS[1] for v in active))
        self.assertTrue(all(v["pass"] and v["idle_v_per_unit"]<=IDLE_LIMIT for v in idle))
