"""Numeric checks for a general ideal bipolar relaxation reference."""
import math
import unittest

from scripts.check_bipolar_relaxation_reference import BipolarReference


class BipolarReferenceTest(unittest.TestCase):
    def test_unequal_rails_have_unequal_intervals_and_absolute_thresholds(self):
        ref = BipolarReference(12, -8, 12_000, 500e-9, 30_000, 10_000)
        self.assertEqual(ref.thresholds, (-2, 3))
        self.assertAlmostEqual(ref.first_rise(-1), .006 * math.log(7 / 6))
        self.assertAlmostEqual(ref.period, .006 * math.log((14 / 9) * (11 / 6)))

    def test_no_fake_period_from_zero_or_positive_lower_rail(self):
        for lo in (0, 2):
            with self.subTest(lo=lo), self.assertRaises(ValueError):
                BipolarReference(5, lo, 12_000, 500e-9, 30_000, 10_000)

    def test_low_start_selection_cannot_predate_saved_threshold(self):
        ref = BipolarReference(12, -8, 12_000, 500e-9, 30_000, 10_000)
        for initial in (-3, -2, float("nan")):
            with self.subTest(initial=initial), self.assertRaises(ValueError):
                ref.first_rise(initial)
