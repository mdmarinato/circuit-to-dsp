"""Sustained binary32 waveform lower-bound and signed attribution controls."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import numpy as np

from scripts import check_native_sustained_peak_attribution as study

class SustainedPeakTests(unittest.TestCase):
    def test_joint_binary32_interval_and_nearest_lower_bound(self):
        c=np.array([1.+2**-24,2.+2**-23,-2.-2**-23,.5])
        s=c.copy();s[-1]+=3e-7
        q,valid,e=study.intersection(c,s)
        self.assertEqual(valid.tolist(),[True,False,False,False])
        self.assertEqual(e[1],2**-23)
        self.assertEqual(e[2],2**-23)
        self.assertTrue(np.array_equal(q[:3],study.nearest(c[:3])))
        self.assertGreater(e[-1],study.BUDGET)

    def test_real_signed_layer_closure_and_code_witness(self):
        d=np.array([.1,1.+2**-24,2.+2**-23]);e=study.nearest(d)
        c=d+1e-10;s=d-1e-10;j=d
        result,q=study.layers(e,d,{"C":c,"S":s,"J":j},e.astype(np.float32).view(np.uint32))
        self.assertLess(result["closure_max"],1e-15)
        self.assertEqual(result["joint_intersection"]["impossible"],1)
        self.assertGreater(result["peaks"]["E_minus_D"]["max_abs"],study.BUDGET)
        self.assertEqual(result["worst"]["S"]["actual_code"],"40000000")
        self.assertEqual(set(q),{"D","S","C","midpoint"})

    def test_frozen_prior_and_population(self):
        self.assertEqual(len(study.SPOTS),7)
        self.assertEqual(sum(len(set(study.policy.choice(o,s) for s in study.policy.STRATEGIES)) for _,o,_,_ in study.SPOTS),10)
        with TemporaryDirectory() as d:
            p=Path(d)/"bad";p.write_text("{}")
            with self.assertRaisesRegex(ValueError,"Frozen report hash"):study.load_prior(p,p)

    def test_nonfinite_rejected(self):
        with self.assertRaises(ValueError):study.nearest(np.array([np.inf]))
        with self.assertRaises(ValueError):study.intersection(np.array([np.nan]),np.array([0.]))
