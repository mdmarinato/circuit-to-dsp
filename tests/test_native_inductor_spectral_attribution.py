"""Full-impulse spectral floor is a separate witness from per-sample rounding."""
import unittest
import numpy as np

from scripts import check_nominal_rate_fidelity as rates
from scripts import check_oversampled_host_fidelity as direct
from scripts import check_native_physical_state_precision as physical
from scripts import check_native_inductor_spectral_attribution as study


class NativeInductorSpectralAttributionTests(unittest.TestCase):
    def test_layer_closure_and_gain_phase_frequency_identity(self):
        f=np.array([20.,1000.,20000.])
        impulse=np.zeros(128);impulse[0]=1.
        traces={k:impulse.copy() for k in study.LABELS}
        traces["A"][1]=.001
        theory=direct.dtft(impulse,f,direct.BASE_RATE)
        report=study.layer_report(traces,theory,f)
        self.assertTrue(report["closure_passed"])
        self.assertEqual(report["layer_metrics"]["Q"]["max_gain_db"],0.)
        self.assertFalse(report["layer_metrics"]["A"]["frequency_gate"])
        for point in report["worst_actual_points"]:
            total=np.array(point["total"])
            summed=sum(map(np.array,point["residual_contributions"].values()))
            np.testing.assert_allclose(total,summed,atol=1e-12,rtol=1e-8)

    def test_nearest_and_extended_dft(self):
        x=np.array([1.+1e-9,-.25,0.,.25])
        rounded=study.nearest(x)
        self.assertEqual(rounded[0],1.)
        e=study.extended_dft(x,20.)
        if np.finfo(np.longdouble).eps < np.finfo(float).eps:
            self.assertAlmostEqual(abs(e-direct.dtft(x,np.array([20.]),direct.BASE_RATE)[0]),0.,places=12)
        else:
            self.assertIsNone(e)

    def test_real_refused_ordered_inductor_exact_trace_and_closure(self):
        case=next(c for c in rates.population() if c.name=="higher_q_rlc:0")
        f,measured,ratios=direct.nominal_reference(case)
        source=rates.diagnostic_source(case,"L",192000,"prewarp")
        impulse=np.zeros(direct.IMPULSE_SAMPLES);impulse[0]=1.
        i,ih=physical.native.js_render(source,impulse,4)
        n,nh=physical.native.js_render(source,direct.series_nonimpulse_stimulus(),4)
        self.assertEqual(ih,nh)
        previous=physical.compare_candidate(case,"L",192000,"prewarp","ordered_two_word",f,
                                              measured["L"],ratios["L"],(i,n,ih))
        report=study.evaluate(case,"L",192000,"prewarp","ordered_two_word",previous)
        self.assertEqual(report["status"],"measured")
        self.assertTrue(report["prior_identity_matches"])
        self.assertTrue(report["closure_passed"])
        self.assertFalse(report["layer_metrics"]["A"]["frequency_gate"])
        self.assertEqual(report["prior_qualification"],"refused")

    def test_prior_exact_report_guard(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/"wrong.json";path.write_text("{}")
            with self.assertRaisesRegex(ValueError,"exact checkpoint"):
                study.prior_map(path)
