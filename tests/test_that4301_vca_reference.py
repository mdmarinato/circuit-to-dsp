"""Exercise signed static gain metrology independently of the vendor archive."""
import unittest

from scripts.check_that4301_vca_reference import analytic_gain_db, measure_gain, probe


class That4301VcaReferenceTest(unittest.TestCase):
    def test_offset_cancels_without_discarding_current_polarity(self):
        self.assertAlmostEqual(measure_gain([-1, 0, 1], [5, 3, 1]), 6.02059991328)

    def test_reversed_flows_and_invalid_scan_are_refused(self):
        for q, signal in (([-1, 0, 1], [1, 2, 3]), ([-1, 0, 2], [3, 2, 1]),
                          ([-1, 0, 1], [3, float("nan"), 1]), ([-1, 0, 1], [1, 1, 1])):
            with self.subTest(q=q, signal=signal), self.assertRaises(ValueError):
                measure_gain(q, signal)

    def test_independent_law_distinguishes_wrong_controls(self):
        correct = analytic_gain_db(0, .065, 55)
        self.assertAlmostEqual(correct, -analytic_gain_db(.065, 0, 55))
        self.assertAlmostEqual(correct, analytic_gain_db(.065, .13, 55))
        self.assertLess(abs(correct), abs(analytic_gain_db(0, .065, 27)))

    def test_foreign_device_is_rejected_before_loading_ngspice(self):
        with self.assertRaisesRegex(ValueError, "macro digest"):
            probe(b"foreign device", 55, 0, 0, 10)
