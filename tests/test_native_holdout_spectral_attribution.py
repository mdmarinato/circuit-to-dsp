"""Actual capture and spectral layer controls, not a qualification rewrite."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from scripts import check_native_holdout_spectral_attribution as study
from scripts import check_native_adaptive_holdout as holdout
from scripts import check_native_quantization_feedback as feedback
from scripts import check_native_polyphase_host as native
from scripts import check_oversampled_host_fidelity as direct


class HoldoutSpectralAttributionTests(unittest.TestCase):
    def test_actual_joint_capture_preserves_output_and_quantizers(self):
        case=next(c for c in holdout.population() if c.name=="holdout_rlc_high_moderate:0")
        source=feedback.shaped_source(case,"L",384000,"prewarp","all")
        x=np.zeros(8192);x[0]=1.
        with feedback.factory("all")(source,384000) as (exe,_):
            prior=native.native_render(exe,x)
        with native.native_executable(source,384000,harness=study.capture_harness(8)) as (exe,_):
            observed=study.capture(exe,x,8)
        np.testing.assert_array_equal(observed["A"],prior)
        self.assertEqual(study.replay_rounding(observed["pre"]).tobytes(),observed["H"].astype(np.float32).tobytes())
        self.assertEqual(study.replay_rounding(observed["D"]).tobytes(),prior.astype(np.float32).tobytes())
        self.assertEqual(len(observed["native_high"]),65536)

    def test_additive_layers_and_separate_quantized_diagnostic(self):
        if np.finfo(np.longdouble).eps>=np.finfo(float).eps:self.skipTest("extended DFT unavailable")
        x=np.zeros(512);x[0]=1.
        traces={k:x*(1.+i*1e-8) for i,k in enumerate(study.LAYERS)}
        traces["Q"]=x;traces["S"]=x
        f=np.array([20.,100.,5000.])
        row=study.layer_metrics(traces,direct.dtft(x,f,48000),f)
        self.assertTrue(row["closure_passed"])
        self.assertEqual(set(row["metrics"]),set(study.LAYERS)|{"Q","S"})
        self.assertEqual(set(row["worst"][0]["contributions"]),
                         {"J_minus_T","I0_minus_J","I1_minus_I0","K_minus_I1","D_minus_K","A_minus_D"})

    def test_bad_capture_factor_and_prior_hash_refuse(self):
        with self.assertRaisesRegex(ValueError,"factor"):
            study.capture_harness(4)
        with TemporaryDirectory() as t:
            p=Path(t)/"bad.json";p.write_text("{}")
            with self.assertRaisesRegex(ValueError,"Frozen report hash"):
                study.prior_map(p,p)
        self.assertEqual(len(study.SPOTS),7)
        self.assertEqual(sum(not v[-1] for v in study.SPOTS),3)
