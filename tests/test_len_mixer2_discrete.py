import json
from pathlib import Path
from unittest import TestCase
import numpy as np
from scripts.check_len_mixer2_discrete import sections,qualified_fits,evaluate,joint_source,FRACTIONS
ROOT=Path(__file__).resolve().parents[1]
class Mixer2DiscreteTests(TestCase):
    def test_mapped_real_sections_preserve_measured_transfer_and_stability(self):
        f=np.array([125.,500.,1000.,5000.,20000.])
        for rate in (48000,384000):
            mapped=rate/np.pi*np.tan(np.pi*f/rate)
            q=np.exp(-2j*np.pi*f/rate)
            for fit in qualified_fits().values():
                sos=sections(fit,rate);actual=np.ones(len(f),complex)
                for b,a in sos:
                    self.assertTrue(np.all(abs(np.roots(a))<1))
                    actual*=np.polynomial.polynomial.polyval(q,b)/np.polynomial.polynomial.polyval(q,a)
                np.testing.assert_allclose(actual,evaluate(fit,mapped),atol=1e-11,rtol=1e-7)
        f=qualified_fits()[(12,FRACTIONS[0],True,0,"out1")]
        self.assertTrue(any(np.any(abs(np.roots(b))>1) for b,a in sections(f,384000)))
        self.assertIn("return (",joint_source(qualified_fits(),12,FRACTIONS[0],False,384000))

    def test_actual_mapped_vs_nominal_refusals(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-mixer2-discrete-268.json").read_text())
        self.assertEqual((len(r["implementations"]),len(r["observations"])),(16,1536))
        for rate,n,nom,mapped in ((48000,672,360,576),(384000,864,600,768)):
            rows=[v for v in r["observations"] if v["rate"]==rate]
            self.assertEqual(len(rows),n)
            for platform in ("JS","native"):
                self.assertEqual(sum(v[platform+"_nominal"].get("pass",False) for v in rows),nom)
                self.assertEqual(sum(v[platform+"_mapped"].get("pass",False) for v in rows),mapped)
                self.assertEqual(sum(v[platform+"_mapped"].get("status")=="outside_mapping_coverage" for v in rows),96)
        self.assertGreater(max(v["max_JS_native_impulse_v"] for v in r["implementations"]),0)
        self.assertFalse(r["actual_detector_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
