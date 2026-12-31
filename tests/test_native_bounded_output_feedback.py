"""Constrained scalar quantizer, impossible cap and actual native replay controls."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import numpy as np

from scripts import check_native_bounded_output_feedback as study

class BoundedOutputFeedbackTests(unittest.TestCase):
    def test_impossible_binary32_cap_and_state_bound(self):
        d=np.array([2.+2**-23]*12+[1.+2**-24]*12)
        for mode in ("baseline","nyq1"):
            for cap,debt in study.VARIANTS.values():
                b,r,f=study.replay(d,mode,cap,debt)
                y=b.view(np.float32).astype(float)
                self.assertTrue(np.all(f[:12,2]))
                self.assertTrue(np.all(f[12:,2]==0))
                self.assertLessEqual(np.max(abs(r)),4*cap)
                self.assertLessEqual(np.max(abs(y[12:]-d[12:])),cap)

    def test_actual_native_replay_partition_and_mutation(self):
        case=next(c for c in study.scalar.planner.population() if c.name=="holdout2_rlc_high_narrow:0")
        x=study.sustained.new_inputs()["multitone_0.8"][:512]
        for obs,mode in (("C","nyq1"),("L","baseline")):
            src=study.feedback.shaped_source(case,obs,384000,"prewarp","all")
            for debt in study.DEBTS:
                h=study.bounded_harness(mode,8,7.5e-8,debt)
                with study.native.native_executable(src,384000,harness=h) as (exe,_):
                    a=study.capture(exe,x);p=study.capture(exe,x,[1,511])
                self.assertTrue(study.same_capture(a,p))
                self.assertTrue(study.replay_matches(a,mode,7.5e-8,debt))
                self.assertTrue(study.control(a,mode,7.5e-8,debt)["replay_refused"])

    def test_strict_witness_decoder(self):
        with self.assertRaises(ValueError):study.decode("0 0 00000000 0 0 2 0\n",1)
        with self.assertRaises(ValueError):study.decode("0 0 00000000 nan 0 0 0\n",1)

    def test_population_and_frozen_acceptance(self):
        self.assertEqual(len(study.SPOTS),14);self.assertEqual(sum(not r[-1] for r in study.SPOTS),2)
        self.assertEqual(len(study.VARIANTS),6)
        with TemporaryDirectory() as d:
            p=Path(d)/"bad";p.write_text("{}")
            with self.assertRaisesRegex(ValueError,"Frozen report hash"):study.load_prior(p,p,p,p)
