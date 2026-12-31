"""Fixed noise-transfer polynomials and actual native-output-only controls."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import numpy as np

from scripts import check_native_holdout_output_feedback as study
from scripts import check_native_adaptive_holdout as holdout
from scripts import check_native_polyphase_host as native
from scripts import check_native_quantization_feedback as feedback


class OutputFeedbackTests(unittest.TestCase):
    def test_predeclared_polynomials_notch_locations(self):
        self.assertEqual(len(study.NTF),8)
        for mode in ("baseline","dc2","ends1","ends2","dc_high","dc2_high"):
            self.assertAlmostEqual(sum((1.,*study.NTF[mode])),0.,places=14)
        for mode in ("nyq1","nyq2","ends1","ends2"):
            self.assertAlmostEqual(sum(a*(-1)**i for i,a in enumerate((1.,*study.NTF[mode]))),0.,places=14)
        z=np.exp(-2j*np.pi*21000/48000)
        for mode in ("dc_high","dc2_high"):
            self.assertLess(abs(sum(a*z**i for i,a in enumerate((1.,*study.NTF[mode])))),1e-14)
        with self.assertRaisesRegex(ValueError,"Unknown"):
            study.output_harness("adaptive")

    def test_actual_pre_output_exact_and_independent_replay(self):
        case=next(c for c in holdout.population() if c.name=="holdout_rlc_high_moderate:0")
        src=feedback.shaped_source(case,"L",384000,"prewarp","all")
        x=np.zeros(512);x[0]=1.
        pre=None
        for mode in ("baseline","dc2_high","ends2"):
            with native.native_executable(src,384000,harness=study.output_harness(mode)) as (exe,_):
                y,d=study.native_capture(exe,x)
                if pre is None:pre=d
                else:np.testing.assert_array_equal(pre,d)
                self.assertEqual(study.replay(mode,d).tobytes(),y.astype(np.float32).tobytes())
                part,pd=study.native_capture(exe,x,[1,511])
                np.testing.assert_array_equal(y,part);np.testing.assert_array_equal(d,pd)

    def test_frozen_prior_hash(self):
        with TemporaryDirectory() as t:
            p=Path(t)/"bad.json";p.write_text("{}")
            with self.assertRaisesRegex(ValueError,"Frozen report hash"):
                study.prior_map(p,p,p)
