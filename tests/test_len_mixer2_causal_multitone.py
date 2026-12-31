import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_mixer2_causal_multitone import TONES,stimulus,SETTLE,WINDOW,TAIL
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
RECEIPTS=ROOT/"database/source-revision-audits"


class Mixer2CausalMultitoneTests(TestCase):
    def test_external_stimulus_coherent(self):
        x=stimulus()
        self.assertEqual(x.shape,(SETTLE+WINDOW+TAIL,6))
        self.assertTrue(np.all(x[-TAIL:]==0.))
        f=[v for pair in TONES for v in pair];t=np.arange(SETTLE,SETTLE+WINDOW)
        w=np.exp(-2j*np.pi*np.outer(np.asarray(f)/48000,t))/WINDOW
        c=w@x[SETTLE:SETTLE+WINDOW]
        for j in range(6):
            self.assertTrue(np.all(abs(c[2*j:2*j+2,j])>.02))
            self.assertTrue(np.all(abs(np.delete(c[:,j],[2*j,2*j+1]))<1e-12))

    def test_actual_external_feedback_simultaneous_refusals_retained(self):
        r=json.loads((RECEIPTS/"len-mixer2-causal-multitone-279.json").read_text())
        self.assertEqual(len(r["hosts"]),8)
        self.assertEqual(len(r["observations"]),192)
        self.assertEqual(sum(v["active"] for v in r["observations"]),144)
        for h in r["hosts"]:
            for modes in h["statistics"].values():
                for m in modes.values():
                    self.assertTrue(m["block_partition_exact"])
                    self.assertTrue(m["reset_exact"])
        for name,counts in (("wide_float_literals",(132,130)),("wide_decimal_literals",(133,133))):
            for criterion,count in zip(("absolute","wire_relative"),counts):
                key=f"{name}_external_feedback_joint_{criterion}"
                self.assertEqual(sum(v[key]["pass"] for v in r["observations"] if v["active"]),count)
                self.assertTrue(all(v[key]["pass"] for v in r["observations"] if not v["active"]))
                self.assertTrue(all(v[f"{name}_{mode}_{kind}_{criterion}"]["pass"] for v in r["observations"]
                                    for mode in ("wide","internal_feedback","external_feedback")
                                    for kind in ("joint","solo") if mode!="external_feedback" or kind!="joint"))
        self.assertFalse(r["refit"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
