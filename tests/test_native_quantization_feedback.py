"""Quantization feedback is an explicit scalar variant, not relaxed admission."""
import unittest
import numpy as np

from scripts import check_nominal_rate_fidelity as rates
from scripts import check_oversampled_host_fidelity as direct
from scripts import check_native_polyphase_host as native
from scripts import check_native_physical_state_precision as physical
from scripts import check_native_quantization_feedback as study


class NativeQuantizationFeedbackTests(unittest.TestCase):
    def test_separate_boundaries_and_explicit_form(self):
        case=next(c for c in rates.population() if c.name=="higher_q_rlc:0")
        original=physical.candidate_source(case,"L",96000,"prewarp","ordered_two_word")
        self.assertEqual(study.shaped_source(case,"L",96000,"prewarp","input"),original)
        self.assertEqual(study.shaped_source(case,"L",96000,"prewarp","output"),original)
        shaped=study.shaped_source(case,"L",96000,"prewarp","kernel")
        self.assertIn("mem output_residual;",shaped)
        self.assertIn("output_residual = new_residual;",shaped)
        self.assertIn("return scalar_out;",shaped)
        self.assertEqual(study.shaped_source(case,"L",96000,"prewarp","all"),shaped)
        for variant in study.VARIANTS:
            harness=study.host_harness(4,variant)
            self.assertEqual("input_residual=0." in harness,variant in ("input","all"))
            self.assertEqual("output_residual=0." in harness,variant in ("output","all"))
        with self.assertRaises(ValueError):
            study.host_harness(4,"unknown")

    def test_emitted_native_residual_keeps_binary_operation_boundaries(self):
        case=next(c for c in rates.population() if c.name=="higher_q_rlc:0")
        source=study.shaped_source(case,"L",96000,"prewarp","kernel")
        with study.factory("kernel")(source,96000) as (exe,_):
            emitted=(exe.parent/"circuit.cpp").read_text()
        for name in ("feedback_low", "scalar_out", "recovered_low", "recovered_high",
                     "high_error", "low_error", "new_residual"):
            self.assertIn("float "+name+";",emitted)
        self.assertIn("_ctx.output_residual = new_residual;",emitted)

    def test_actual_factor_one_host_control_is_unchanged(self):
        case=rates.population()[0]
        values=direct.series_nonimpulse_stimulus()
        source=physical.candidate_source(case,"C",48000,"ordinary","ordered_two_word")
        with study.attribution.factory(physical.HOST)(source,48000) as (exe,_):
            baseline=native.native_render(exe,values)
        for variant in ("input","output"):
            with self.subTest(variant=variant), study.factory(variant)(source,48000) as (exe,_):
                np.testing.assert_array_equal(native.native_render(exe,values),baseline)

    def test_actual_all_feedback_and_reset(self):
        case=next(c for c in rates.population() if c.name=="higher_q_rlc:0")
        f,refs,ratios=direct.nominal_reference(case)
        source=rates.diagnostic_source(case,"L",96000,"prewarp")
        impulse=np.zeros(direct.IMPULSE_SAMPLES);impulse[0]=1.
        i,ih=native.js_render(source,impulse,2)
        n,nh=native.js_render(source,direct.series_nonimpulse_stimulus(),2)
        self.assertEqual(ih,nh)
        result=study.evaluate(case,"L",96000,"prewarp","all",f,refs["L"],ratios["L"],(i,n,ih))
        self.assertEqual(result["status"],"measured")
        self.assertEqual(result["qualification"],"qualified" if result["js_reference_ok"]
                         and result["native_frequency_ok"] and result["native_waveform_ok"] else "refused")
        witness=native.state_witness(case,"R",4,"prewarp",executable=study.factory("all"),
            source_function=lambda c,o,r,m:study.shaped_source(c,o,r,m,"all"))
        self.assertEqual(witness["status"],"measured")
        self.assertGreater(witness["negative_difference"],1e-6)

    def test_report_preserves_output_identity_and_all_alternatives(self):
        from unittest.mock import patch
        case=next(c for c in rates.population() if c.name=="higher_q_rlc:0")
        selection=("higher_q_rlc","L",96000,"prewarp")
        measured={"status":"measured","qualification":"qualified"}
        previous={selection:{study.FORM:measured}}
        with patch.object(study.rates,"population",return_value=[case]), \
             patch.object(study.direct,"nominal_reference",return_value=([20.],{"L":[1.]},{"L":0.})), \
             patch.object(study.native,"SPOTS",[selection]), \
             patch.object(study.native,"js_render",return_value=(np.zeros(1),"same")), \
             patch.object(study.physical,"compare_candidate",return_value=measured), \
             patch.object(study,"evaluate",return_value=measured), \
             patch.object(study.direct,"STATE_SPOTS",[]):
            report=study.run(previous)
        row=report["cases"][0]
        self.assertEqual(row["output"],"L")
        self.assertEqual(set(row["alternatives"]),set(study.VARIANTS))
        self.assertEqual(row["alternatives"]["output"],measured)
        self.assertTrue(row["baseline_matches"])
        self.assertEqual(report["status"],"measured")

    def test_exact_prior_identity_guard(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as tmp:
            p=Path(tmp)/"malformed.json";p.write_text("{}")
            with self.assertRaisesRegex(ValueError,"exact checkpoint"):
                study.prior_map(p)
