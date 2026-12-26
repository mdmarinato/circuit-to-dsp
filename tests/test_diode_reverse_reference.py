"""Confirm the reverse-biased device reference without generating media."""
import unittest

from scripts.check_diode_reverse_reference import run


class DiodeReverseReferenceTests(unittest.TestCase):
    def test_device_law_attributes_the_ladder_reference_disagreement(self):
        report = run()
        self.assertEqual(len(report["voltages_v"]), 11)
        self.assertEqual(len(report["ladder_bias_v"]), 9)
        observation = report["observed"]
        self.assertGreater(observation["prior_point_ideal_gain_error_v_per_v"],
                           10000 * observation["prior_point_piecewise_gain_error_v_per_v"])
