"""Test that interval agreement cannot hide the absolute pitch mismatch."""

import unittest

import numpy as np

from scripts.check_ca72_r8_reference import KEYS, cents, comparison, frequency, revision_check


class Ca72R8ReferenceTests(unittest.TestCase):
    def test_matching_pitch_intervals_do_not_certify_absolute_pitch(self):
        results = {key: {"hz": hz * 1.04, "publisher_hz": hz,
                         "error_cents": cents(hz * 1.04, hz)}
                   for key, hz in zip((12, 24, 36), (175., 350., 700.))}
        check = comparison(results, 700)
        self.assertAlmostEqual(check["interval_error_cents"], 0.)
        self.assertGreater(check["absolute_high_point_error_cents"], 60.)
        self.assertFalse(check["passed"])
        self.assertLess(check["wrong_one_volt_per_octave_delta_cents"], -60.)

    def test_truncated_or_tiny_ramp_cannot_qualify(self):
        t = np.linspace(0., .1, 10001)
        ramp = 2 * np.sin(2*np.pi*180*t) - 2
        result = frequency(np.column_stack((t, ramp)), .1)
        self.assertAlmostEqual(result["hz"], 180., places=4)
        with self.assertRaisesRegex(ValueError, "stopped early"):
            frequency(np.column_stack((t[:-500], ramp[:-500])), .1)
        with self.assertRaisesRegex(ValueError, "collapsed"):
            frequency(np.column_stack((t, (ramp+2)*.1-2)), .1)

    def test_revision_check_requires_both_resistor_swap_directions(self):
        cases = {name: {key: {"error_cents": error} for key in KEYS}
                 for name, error in (
                     ("current", 70.), ("current_with_legacy_r38", .0009),
                     ("historical", -.0002), ("historical_with_current_r38", 70.),
                 )}
        self.assertTrue(revision_check(cases))
        cases["historical_with_current_r38"][12]["error_cents"] = 0.
        self.assertFalse(revision_check(cases))
        cases["historical_with_current_r38"][12]["error_cents"] = 70.
        del cases["historical"][36]
        self.assertFalse(revision_check(cases))
