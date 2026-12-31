"""A technical multitone control is distinct from the earlier impulse."""
import json
from pathlib import Path
from unittest import TestCase
import numpy as np
from scripts.check_len_buff_mult_nonimpulse import stimulus,TONES,SETTLE,N,BASE,TAIL,WAVE_LIMIT
from scripts.check_len_buff_mult_external import FREQS

ROOT=Path(__file__).resolve().parents[1]

class LenBuffMultNonimpulseTest(TestCase):
    def test_deterministic_disjoint_coherent_stimulus(self):
        x=stimulus()
        self.assertTrue(np.array_equal(x,stimulus()))
        self.assertEqual(x.shape,(N+SETTLE+TAIL,2))
        self.assertFalse(set(TONES)&set(FREQS))
        self.assertLess(np.max(abs(x)),.15)
        self.assertEqual(np.max(abs(x[-TAIL:])),0)
        n=np.arange(SETTLE,SETTLE+N)
        phasors=2/N*np.exp(-2j*np.pi*np.outer(np.asarray(TONES)/BASE,n))@x[n]
        self.assertLess(np.max(abs(phasors[:3,1])),1e-12)
        self.assertLess(np.max(abs(phasors[3:,0])),1e-12)

    def test_preserve_actual_stateful_host_measurement(self):
        d=json.loads((ROOT/"database/source-revision-audits/len-buff-mult-nonimpulse-196.json").read_text())
        self.assertEqual(d["observation_count"],288)
        self.assertEqual([(x["count"],x["JS_passed"],x["native_passed"]) for x in d["summary"]],[(90,90,90),(198,198,198)])
        self.assertTrue(all(x["native_reset_exact"] and x["JS_partition_peak_v"]<=1e-12 and x["JS_native_raw_peak_v"]<=WAVE_LIMIT for x in d["hosts"]))
        self.assertFalse(d["whole_circuit_DSP_qualified"])
