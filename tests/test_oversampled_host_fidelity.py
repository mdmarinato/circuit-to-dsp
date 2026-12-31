"""Real multirate diagnostic: measured delay, anti-aliasing and kernel state."""
import unittest
import numpy as np

from scripts import check_nominal_rate_fidelity as rate_study
from scripts import check_oversampled_host_fidelity as study


class OversampledHostTests(unittest.TestCase):
    def test_frozen_symmetric_taps_and_causal_wire_delay(self):
        impulse = np.zeros(512)
        impulse[0] = 1.
        for factor in study.FACTORS:
            with self.subTest(factor=factor):
                kernel = study.taps(factor)
                self.assertEqual(len(kernel), 1 if factor == 1 else 64 * factor + 1)
                np.testing.assert_array_equal(kernel, kernel[::-1])
                self.assertAlmostEqual(float(kernel.sum()), 1., places=14)
                trace = study.decimate(study.interpolate(impulse, factor), factor)
                self.assertEqual(int(np.argmax(abs(trace))), 0 if factor == 1 else 64)
                blocked = study.partition(len(impulse))
                np.testing.assert_allclose(study.decimate(study.interpolate(impulse, factor, blocked),
                                                          factor, blocked),
                                           trace, atol=1e-12, rtol=0.)

    def test_invalid_fir_state_factor_and_partition_rejected(self):
        for invocation in (lambda: study.taps(3),
                           lambda: study.interpolate([1., np.nan], 2),
                           lambda: study.interpolate([1., 2.], 2, [1]),
                           lambda: study.decimate([1., 2., 3.], 2),
                           lambda: study.fir_chunk([1.], np.ones(3), np.zeros(1))):
            with self.assertRaises(ValueError):
                invocation()

    def test_resampler_witnesses_and_naive_folded_tone_control(self):
        for factor in study.FACTORS[1:]:
            with self.subTest(factor=factor):
                row = study.resampler_witness(factor)
                self.assertEqual(row["status"], "measured")
                self.assertGreaterEqual(row["one_filter_stop_rejection_db"], 80.)
                self.assertTrue(all(x["passed"] for x in row["images"] + row["aliases"]))
        samples = np.arange((study.TONE_SAMPLES + study.SETTLE_SAMPLES) * 2)
        tone = np.cos(2 * np.pi * 28000 * samples / 96000)
        naive = tone[::2][-study.TONE_SAMPLES:]
        filtered = study.decimate(tone, 2)[-study.TONE_SAMPLES:]
        self.assertGreater(study.band_amplitude(naive, 20000, 48000), .99)
        self.assertLess(study.band_amplitude(filtered, 20000, 48000), 10 ** (-70 / 20))

    def test_factor_one_theory_is_discrete_kernel(self):
        case = rate_study.population()[0]
        f = rate_study.frequency_grid(case)
        for mode in rate_study.MODES:
            np.testing.assert_allclose(study.multirate_theory(case, "C", f, 1, mode),
                                       rate_study.discrete(case, "C", f, 48000, mode),
                                       atol=1e-15, rtol=1e-15)

    def test_actual_compiled_path_and_state_negative_control(self):
        case = rate_study.population()[0]
        f, refs, ratios = study.nominal_reference(case)
        row = study.compiled_attempt(case, "C", 4, "ordinary", f, refs["C"], ratios["C"])
        self.assertEqual(row["status"], "measured")
        self.assertEqual(row["extra_delay_samples"], 64)
        self.assertTrue(row["meets_diagnostic_target"])
        self.assertTrue(rate_study.within_implementation_limits(row["implementation_errors"]))
        state = study.state_witness(case, "C", 4, "ordinary")
        self.assertEqual(state["status"], "measured")
        self.assertTrue(state["kernel_same_partition"])
        self.assertTrue(state["kernel_reset_deterministic"])
        self.assertLessEqual(state["host_peak_difference"], 1e-12)
        self.assertGreater(state["negative_host_difference"], 1e-6)
