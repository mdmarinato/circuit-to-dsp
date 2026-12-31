"""Native stage instrumentation and fixed coherent sustained-signal checks."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from scripts import check_native_spectral_dynamics as study
from scripts import check_native_quantization_feedback as feedback
from scripts import check_nominal_rate_fidelity as rates
from scripts import check_native_polyphase_host as native
from scripts import check_oversampled_host_fidelity as direct


class NativeSpectralDynamicsTests(unittest.TestCase):
    def test_stimulus_window_peak_and_coherence(self):
        for a in study.AMPLITUDES:
            x=study.stimulus(a)
            self.assertEqual(len(x),9600)
            self.assertLessEqual(np.max(abs(x)),a+1e-15)
            np.testing.assert_allclose(abs(study.coherent(x)),a/4,atol=1e-13,rtol=0)
        self.assertEqual(study.FREQUENCIES,(20,1000,10000,20000))

    def test_real_instrumented_stage_and_ordinary_control(self):
        rc=next(c for c in rates.population() if c.name=="rc:0")
        p=study.stage_check(rc,2)
        self.assertEqual(p["status"],"measured")
        self.assertTrue(p["ordinary_control"])
        self.assertEqual((len(p["images"]),len(p["aliases"])),(3,3))
        self.assertEqual(p["wire_peak"],direct.DELAY)
        self.assertEqual(p["qualified"],p["wire_ok"] and p["analytic_stop_db"]>=direct.STOP_DB and all(x["passed"] for x in p["images"]+p["aliases"]))
        with self.assertRaises(ValueError):
            study.probe_harness(1)

    def test_real_stage_mismatched_frames_fail_closed(self):
        rc=next(c for c in rates.population() if c.name=="rc:0")
        src=feedback.shaped_source(rc,"C",96000,"ordinary","all")
        with native.native_executable(src,96000,harness=study.probe_harness(2)) as (exe,_):
            with self.assertRaisesRegex(ValueError,"Partial high-rate"):
                study.stage_render(exe,[.1,.2,.3],2,"alias")
            img=study.stage_render(exe,[1.,0.,0.],2,"image")
            self.assertEqual(len(img),6)
            ali=study.stage_render(exe,[1.,0.,0.,0.,0.,0.],2,"alias")
            self.assertEqual(len(ali),3)

    def test_prior_exact_identity_guard(self):
        with TemporaryDirectory() as temp:
            p=Path(temp)/"bad.json";p.write_text("{}")
            with self.assertRaisesRegex(ValueError,"exact checkpoint"):
                study.prior_map(p)

    def test_factor_one_actual_sustained_baseline_and_all_attempts(self):
        rc=next(c for c in rates.population() if c.name=="rc:0")
        src=feedback.shaped_source(rc,"C",48000,"ordinary","all")
        ref=rates.diagnostic_source(rc,"C",48000,"ordinary")
        impulse=np.zeros(direct.IMPULSE_SAMPLES);impulse[0]=1.
        prior={}
        with feedback.factory("all")(src,48000) as (exe,identity):
            prior["identity"]=identity
            for label,x in (("impulse",impulse),("nonimpulse",direct.series_nonimpulse_stimulus())):
                y=native.native_render(exe,x); js,_=native.js_render(ref,x,1)
                prior[label]={"native_sha256":direct.trace_hash(y),"original_js_sha256":direct.trace_hash(js)}
        p=study.sustained(rc,"C",48000,"ordinary",prior)
        self.assertEqual(p["status"],"measured")
        self.assertTrue(p["baseline_matches"])
        self.assertEqual(len(p["attempts"]),2)
        self.assertTrue(all(x["partition_equal"] for x in p["attempts"]))
        self.assertTrue(all(x["reset_negative_peak"]>1e-6 for x in p["attempts"]))
