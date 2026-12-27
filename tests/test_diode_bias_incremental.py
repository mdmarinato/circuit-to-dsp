"""Check finite DC perturbations without generating media."""

import unittest

from scripts.check_diode_bias_incremental import run


class DiodeBiasIncrementalTest(unittest.TestCase):
    def test_bias_gain_and_negative_controls(self):
        report = run()
        self.assertEqual(len(report["bias_v"]), 9)
        gains = report["native_gain_v_per_v"]
        self.assertLess(gains[0], .08)
        self.assertGreater(gains[4], .7)
        self.assertLess(gains[-1], .08)
        self.assertTrue(all(value > .4 for value in report["negative_control_peak_v_per_v"].values()))
