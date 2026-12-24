"""Validate paired deadline accounting separately from numerical streaming."""

import unittest
import numpy as np
from scripts.check_self_sensing_sw_clock_density import summary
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


    def test_batch_crossing_one_call_budget_is_not_an_individual_overrun(self):
        # One dense call overruns; the batch arm records only total timing.
        values = np.array([[1000, 400, 900, 30, 1, 0, 900, 800],
                           [500, 400, 40, 30, 0, 0, 450, 420]], dtype=float)
        got = summary(values)
        self.assertEqual(got["individual_overruns_observed_in_per_call_arm"], {"wall": 1, "thread_cpu": 0})
        self.assertEqual(got["once_per_group"]["wall"]["over_budget"], 0)
        self.assertEqual(got["groups_reaching_a_single_block_budget"]["batch_wall"], 1)
