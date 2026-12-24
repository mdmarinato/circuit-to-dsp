"""Numerical controls for sampling native ZOH output near a discontinuity."""
import unittest

import numpy as np

from scripts.check_factory_compressor import sample_held_output


class CompressorReferenceSamplingTests(unittest.TestCase):
    def test_original_point_74_bracket_uses_verified_native_right_value(self):
        times = np.array([.73999999899999991, .74000014072335596])
        drive = np.array([-.07099715897877, .125])
        outputs = np.array([-.051405344178143, .09050606921489])
        self.assertLess(np.interp(.74000002, times, outputs), 0)
        sampled = sample_held_output(np.array([.74]), np.array([.125]), times, drive, outputs, 44100, 16)
        np.testing.assert_array_equal(sampled, [outputs[-1]])

    def test_steady_right_hand_bracket_preserves_interpolation(self):
        times = np.array([.740000001, .740000101])
        outputs = np.array([.09, .10])
        sampled = sample_held_output(np.array([.74]), np.array([.125]), times,
                                     np.full(2, .125), outputs, 44100, 16)
        np.testing.assert_array_equal(sampled, np.interp([.74000002], times, outputs))

    def test_wrong_side_missing_late_or_invalid_trace_cannot_pass(self):
        cases = (
            ([.73999999899999991, .74000014072335596], [-.07, -.07], "does not match"),
            ([.739999999, .74000001], [-.07, .125], "Missing right-hand"),
            ([.739999999, .740003], [-.07, .125], "outside the held"),
            ([.739999999, .7400002], [-.07, np.nan], "Invalid native"),
            ([.7400002, .7400001], [-.07, .125], "Invalid native"),
        )
        for times, drive, detail in cases:
            with self.subTest(detail=detail), self.assertRaisesRegex(ValueError, detail):
                sample_held_output(np.array([.74]), np.array([.125]), np.array(times),
                                   np.array(drive), np.array([-.051, .0905]), 44100, 16)

    def test_next_sample_boundary_limits_even_with_large_step_allowance(self):
        with self.assertRaisesRegex(ValueError, "outside the held"):
            sample_held_output(np.array([.74]), np.array([.125]),
                               np.array([.74, .74002268]), np.array([.125, .125]),
                               np.array([.09, .09]), 44100, 1)
