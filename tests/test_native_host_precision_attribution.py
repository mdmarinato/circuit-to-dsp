"""Native precision variants must preserve baseline and attribution axes."""
import unittest
import numpy as np

from scripts import check_nominal_rate_fidelity as rates
from scripts import check_oversampled_host_fidelity as direct
from scripts import check_native_polyphase_host as native
from scripts import check_native_host_precision_attribution as study


class NativePrecisionAttributionTests(unittest.TestCase):
    def test_fixed_population_and_explicit_precision_variants(self):
        self.assertEqual(len(native.SPOTS), 15)
        f32 = study.precision_harness(4, "wide_accum_f32_taps")
        f64 = study.precision_harness(4, "wide_accum_f64_taps")
        self.assertIn("constexpr float taps[H]", f32)
        self.assertIn("constexpr double taps[H]", f64)
        for source in (f32, f64):
            self.assertIn("double interp=0.", source)
            self.assertIn("double out=0.", source)
            self.assertIn("static_cast<float>(interp)", source)
            self.assertIn("--kernel-only", source)
        with self.assertRaises(ValueError):
            study.precision_harness(4, "unknown")

    def test_factor_one_unchanged_actual_native_trace(self):
        case = rates.population()[0]
        source = rates.diagnostic_source(case, "C", 48000, "ordinary")
        values = direct.series_nonimpulse_stimulus()
        with native.native_executable(source, 48000) as (exe, _):
            baseline = native.native_render(exe, values)
        for variant in study.VARIANTS:
            with self.subTest(variant=variant), study.factory(variant)(source, 48000) as (exe, _):
                np.testing.assert_array_equal(native.native_render(exe, values), baseline)

    def test_actual_kernel_projection_keeps_rounding_separate(self):
        case = rates.population()[0]
        frequencies, ref, _ = direct.nominal_reference(case)
        row = study.kernel_projection(case, "C", 192000, "ordinary", frequencies, ref["C"])
        self.assertIn("not a native host qualification", row["scope"])
        self.assertEqual(set(row["observations"]), {"impulse","nonimpulse"})
        for observation in row["observations"].values():
            self.assertGreaterEqual(observation["high_input_rounding_peak"], 0.)
            self.assertGreaterEqual(observation["high_native_kernel_vs_same_input_js_peak"], 0.)
            self.assertRegex(observation["base_projected_sha256"], r"^[0-9a-f]{64}$")

    def test_prior_report_must_be_exact(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as tmp:
            p = Path(tmp) / "tampered.json"
            p.write_text("{}")
            with self.assertRaisesRegex(ValueError, "exact checkpoint"):
                study.prior_map(p)
