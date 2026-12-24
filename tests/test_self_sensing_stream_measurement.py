"""Validate paired deadline accounting separately from numerical streaming."""

import unittest
import numpy as np
from scripts.check_self_sensing_sw_stream import summarize_pair


class PairedMeasurementTest(unittest.TestCase):
    def test_counts_paired_outcomes_and_keeps_budget_equality(self):
        got = summarize_pair(np.array([[10, 9], [14, 9], [15, 12], [9, 11]], dtype=float), 10.)
        self.assertEqual(got["wall"]["over_budget"], 2)
        self.assertEqual(got["thread_cpu"]["over_budget"], 2)
        self.assertEqual(got["over_budget_wall_only"], 1)
        self.assertEqual(got["over_budget_cpu_only"], 1)
        self.assertEqual(got["over_budget_both"], 1)
        self.assertEqual(got["max_wall_minus_thread_cpu_us"], 5.)

    def test_invalid_clock_read_does_not_enter_distributions(self):
        for values in ([], [[1, np.nan]], [[1, -1]], [[1]], [[1, 2, 3]]):
            with self.subTest(values=values), self.assertRaises(ValueError):
                summarize_pair(np.asarray(values), 10.)
