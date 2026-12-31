import gzip
import json
from pathlib import Path
from unittest import TestCase
import numpy as np
from scripts.check_len_audiout_coherent_discrete import sections,source,RATES
from scripts.check_len_audiout_coherent_fit import candidates,FRACTIONS,FIXTURES
from scripts.check_len_mixer2_signal_fit import evaluate

ROOT=Path(__file__).resolve().parents[1]


class AudioutCoherentDiscreteTests(TestCase):
    def test_stable_sections_match_frozen_mapping(self):
        fits=candidates()
        for rate in RATES:
            for fit in fits.values():
                f=np.asarray([110.,980.,2900.,6700.])
                z=np.exp(-2j*np.pi*f/rate)
                h=np.ones(len(f),complex)
                for b,a in sections(fit,rate):
                    self.assertTrue(np.all(abs(np.roots(a))<1))
                    h*=np.polynomial.polynomial.polyval(z,b)/np.polynomial.polynomial.polyval(z,a)
                mapped=rate/np.pi*np.tan(np.pi*f/rate)
                np.testing.assert_allclose(h,evaluate(fit,mapped),rtol=2e-5,atol=1e-12)
        self.assertIn("fun route(x0:real,x1:real)",source(fits,12,FRACTIONS[0],FIXTURES[0],384000))

    def test_actual_tail_and_precision_refusals_retained(self):
        r=json.loads(gzip.decompress((ROOT/"database/source-revision-audits/len-audiout-coherent-discrete-290.json.gz").read_bytes()))
        self.assertEqual(len(r["hosts"]),32)
        self.assertEqual(len(r["observations"]),3584)
        for rate,nom,mapped in ((48000,(200,270),(536,603)),(384000,(360,329),(664,600))):
            a=[x for x in r["observations"] if x["rate"]==rate and x["active"]]
            i=[x for x in r["observations"] if x["rate"]==rate and not x["active"]]
            self.assertEqual(len(a),896)
            self.assertEqual(len(i),896)
            for name,v1,v2 in zip(("JS","native"),nom,mapped):
                self.assertEqual(sum(v[name+"_nominal"]["pass"] for v in a),v1)
                self.assertEqual(sum(v[name+"_mapped"].get("pass",False) for v in a),v2)
                self.assertTrue(all(v[name+"_nominal"]["pass"] for v in i))
                self.assertEqual(sum("status" in v[name+"_mapped"] for v in a),128 if rate==48000 else 0)
        self.assertGreater(max(v["JS_final64_v"] for v in r["hosts"]),1e-6)
        self.assertFalse(r["whole_circuit_DSP_qualified"])
