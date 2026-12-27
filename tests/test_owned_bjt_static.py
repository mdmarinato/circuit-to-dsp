"""Verify the authored NPN DC benchmark without media or circuit export."""

import unittest

from scripts.check_owned_bjt_static import run


class OwnedBjtStaticTests(unittest.TestCase):
    def test_terminal_currents_and_wrong_device_law_controls(self):
        report = run()
        self.assertEqual(report["points_per_model"], 174)
        self.assertEqual(report["terminals"], ["base", "collector", "emitter"])
        for model, results in report["models"].items():
            with self.subTest(model=model):
                self.assertLess(max(results["peak_abs_a"]), 7e-8)
                self.assertGreater(results["no_reverse_peak_error_a"], 8e-3)
                self.assertGreater(results["wrong_early_peak_error_a"], 7e-4)
