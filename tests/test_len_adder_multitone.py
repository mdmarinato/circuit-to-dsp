import itertools
import json
from pathlib import Path
from unittest import TestCase
import numpy as np
from scripts.check_len_adder_multitone import stimulus,N,SETTLE,FREQS,BASE,AMP

ROOT=Path(__file__).resolve().parents[1]

class AdderMultitoneTests(TestCase):
    def test_original_synthetic_stimuli_have_distinct_coherent_tones(self):
        x=stimulus()
        self.assertEqual(x.shape,(N+SETTLE,6))
        bins=np.abs(np.fft.rfft(x[SETTLE:],axis=0))*2/N
        for i,f in enumerate(FREQS):
            k=int(f*N/BASE)
            self.assertAlmostEqual(bins[k,i],AMP,places=12)
            self.assertLess(np.max(np.delete(bins[:,i],k)),1e-12)
    def test_actual_exhaustive_mask_stream_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-adder-multitone-209.json").read_text())
        self.assertEqual(r["factor"],8)
        self.assertEqual(len(r["observations"]),1536)
        expected={(rail,"".join(map(str,b)),driver,out) for rail in (12,15)
                  for b in itertools.product((0,1),repeat=6) for driver in range(1,7) for out in (1,2)}
        actual={(v["rail_v"],v["mask"],v["driver"],v["output"]) for v in r["observations"]}
        self.assertEqual(actual,expected)
        active=[v for v in r["observations"] if v["expected_active"]]
        self.assertEqual(len(active),384)
        for v in r["observations"]:
            self.assertEqual(v["expected_active"],v["mask"][v["driver"]-1]=="1" and v["output"]==(v["driver"]-1)//3+1)
            self.assertTrue(v["JS"]["pass"]);self.assertTrue(v["native"]["pass"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
