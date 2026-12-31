import json
from pathlib import Path
from unittest import TestCase
import numpy as np
from scripts.check_len_mixer2_nominal_discrete import qualified_candidates
from scripts.check_len_mixer2_discrete import sections
from scripts.check_len_mixer2_nominal_numerator import evaluate
ROOT=Path(__file__).resolve().parents[1]
class Mixer2NominalDiscreteTests(TestCase):
    def test_explicit_candidate_keeps_frozen_stable_denominator(self):
        f=np.array([110.,460.,975.,16600.,19800.])
        q=np.exp(-2j*np.pi*f/384000)
        for c in qualified_candidates().values():
            a=np.ones(len(f),complex)
            for b,d in sections(c,384000):
                self.assertTrue(np.all(abs(np.roots(d))<1))
                a*=np.polynomial.polynomial.polyval(q,b)/np.polynomial.polynomial.polyval(q,d)
            np.testing.assert_allclose(a,evaluate(c,f,384000),rtol=1e-7,atol=1e-12)
            with self.assertRaises(ValueError):sections(c,48000)

    def test_actual_native_reverse_path_precision_refusals_retained(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-mixer2-nominal-discrete-271.json").read_text())
        self.assertEqual(len(r["hosts"]),8)
        a=[v for v in r["observations"] if v["active"]];i=[v for v in r["observations"] if not v["active"]]
        self.assertEqual((len(a),len(i)),(504,168))
        self.assertTrue(all(v["JS"]["pass"] for v in a+i))
        self.assertTrue(all(v["native"]["pass"] for v in i))
        bad=[v for v in a if not v["native"]["pass"]]
        self.assertEqual(len(bad),12)
        self.assertTrue(all(v["port"]=="out1" and not v["output1_patched"] and v["driver"]>=3 for v in bad))
        self.assertFalse(r["causal_host_qualified"])
        self.assertFalse(r["actual_detector_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
