"""Confirm timing and the bias path are not conflated with pin-discharge timing."""

import unittest

from scripts.check_circuitjs_timer_feedback import measure, oracle, validate


class TimerFeedbackTest(unittest.TestCase):
    def test_bias_changes_discharge_floor_and_crossing_feasibility(self):
        normal = oracle(1_000_000)
        self.assertLess(normal["low_target_v"], .1)
        self.assertAlmostEqual(normal["steady_low_s"], .0021041852)
        self.assertGreater(normal["first_fall_s"], normal["steady_high_s"])
        critical = normal["critical_bias_ohms"]
        self.assertIsNotNone(oracle(critical + 1)["steady_low_s"])
        self.assertIsNone(oracle(critical)["steady_low_s"])
        self.assertIsNone(oracle(10_000)["steady_low_s"])

    def test_negative_trace_rejects_an_extra_rise(self):
        ref = oracle(10_000)
        control = {"rises_s": [1e-5], "falls_s": [.00166],
                   "end_timing_v": 5.00025, "end_high": False}
        validate(control, ref)
        with self.assertRaisesRegex(ValueError, "unexpectedly retriggered"):
            validate({**control, "rises_s": [1e-5, .006]}, ref)

    def test_wrong_node_or_wrong_switch_direction_does_not_score(self):
        def row(i, t, output, supply=10):
            return f"{i * 5e-6} 0 {t} {supply} {output} 0 6.66644 | " + "0 " * 18
        okay = [row(1, .001, 0), row(2, 6.667, 10), row(3, 6.663, 0)]
        self.assertEqual(len(measure("\n".join(okay), 3)["falls_s"]), 1)
        for wrong, message in (
            ([*okay[:2], row(3, 6.663, 0, 5)], "node mapping"),
            ([okay[0], row(2, 6.665, 10), okay[-1]], "wrong side"),
        ):
            with self.subTest(wrong=wrong), self.assertRaisesRegex(ValueError, message):
                measure("\n".join(wrong), 3)
