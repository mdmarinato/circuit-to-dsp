"""Shared tuple diagnostic regression controls."""
import unittest
import numpy as np

from scripts import check_native_shared_observations as study
from scripts import check_native_quantization_feedback as feedback
from scripts import check_native_polyphase_host as native
from scripts import check_nominal_rate_fidelity as rates
from scripts import check_oversampled_host_fidelity as direct


class NativeSharedObservationTests(unittest.TestCase):
    def test_shared_recurrence_once_and_output_residuals_separate(self):
        for name,rate in (("rc:0",192000),("higher_q_rlc:0",384000)):
            case=next(c for c in rates.population() if c.name==name)
            source=study.shared_source(case,rate)
            self.assertEqual(source.count("  previous_input = x;"),1)
            for output in case.outputs:
                self.assertEqual(source.count(f"  mem o_{output}_output_residual;"),1)
                self.assertEqual(source.count(f"  o_{output}_output_residual = "),1)
            self.assertEqual(source.count("  val input_s = "),1)
            self.assertEqual(source.count("fun filter_multi("),1)

    def test_real_compiled_tuple_and_shared_native_exact(self):
        for name,rate in (("rc:0",192000),("higher_q_rlc:0",384000)):
            case=next(c for c in rates.population() if c.name==name)
            x=direct.series_nonimpulse_stimulus()[:257];factor=rate//48000
            source=study.shared_source(case,rate);harness=study.shared_harness(factor,len(case.outputs))
            js,_=study.shared_js_render(source,x,factor,len(case.outputs))
            with native.native_executable(source,rate,harness=harness) as (exe,_):
                actual=study.shared_native_render(exe,x,len(case.outputs),factor)
                np.testing.assert_array_equal(actual,study.shared_native_render(exe,x,len(case.outputs),factor,[1,256]))
            for i,out in enumerate(case.outputs):
                scalar=feedback.shaped_source(case,out,rate,"ordinary","all")
                scalar_js,_=native.js_render(scalar,x,factor)
                with feedback.factory("all")(scalar,rate) as (exe,_):
                    scalar_native=native.native_render(exe,x)
                np.testing.assert_array_equal(js[i],scalar_js)
                np.testing.assert_array_equal(actual[i],scalar_native)

    def test_changed_scalar_boundary_refuses(self):
        case=next(c for c in rates.population() if c.name=="rc:0")
        source=feedback.shaped_source(case,"C",192000,"ordinary","all")
        with self.assertRaisesRegex(ValueError,"state boundary"):
            study.split_scalar(source.replace("val a0_r_e =", "val unexpected ="),1)

    def test_invalid_shared_scope_rejected(self):
        with self.assertRaises(ValueError):
            study.shared_harness(1,2)
        with self.assertRaises(ValueError):
            study.shared_harness(4,1)
