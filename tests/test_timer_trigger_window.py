"""Controls for the offline numerical one-shot boundary."""
import unittest

import numpy as np

from scripts.check_timer_trigger_window import SETUP, WIDTH, expected, falling_edge


class TriggerWindowTest(unittest.TestCase):
    def test_margin_boundary_is_not_inferred_from_equal_end_times(self):
        self.assertTrue(expected(WIDTH - SETUP)["meets_10us_release_margin"])
        just_late = expected(WIDTH - SETUP + 1e-9)
        self.assertFalse(just_late["meets_10us_release_margin"])
        self.assertEqual(just_late["fixed_edge_s"], just_late["level_qualified_edge_s"])

    def test_late_trigger_distinguishes_predicates(self):
        long = expected(.08)
        self.assertFalse(long["meets_10us_release_margin"])
        self.assertEqual(long["level_qualified_edge_s"], .08)
        self.assertLess(long["fixed_edge_s"], .055)

    def test_no_ambiguous_or_nonfinite_transition(self):
        time = np.arange(5)
        self.assertEqual(falling_edge(time, np.array([1, 1, 0, 0, 0])), 1.5)
        for trace in ([1, 0, 1, 0, 0], [1, 1, 1, 1, 1], [0, 0, 1, 0, 0],
                      [1, 1, float("nan"), 0, 0], [1, 1, 0, 0]):
            with self.subTest(trace=trace), self.assertRaises(ValueError):
                falling_edge(time, np.array(trace))
        with self.assertRaises(ValueError):
            falling_edge(np.array([0, 1, 2, 2, 4]), np.array([1, 1, 0, 0, 0]))
