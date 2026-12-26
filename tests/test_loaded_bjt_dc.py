"""Keep the loaded-BJT comparison and negative controls in the numeric lane."""

import unittest

from scripts.check_loaded_bjt_dc import run


class LoadedBjtDcTests(unittest.TestCase):
    def test_resistive_load_sweeps_and_negative_controls(self):
        report = run()
        self.assertEqual(len(report["drive_v"]), 49)
        self.assertEqual(set(report["loads_ohms"]), {"2200", "4700"})
        for load, result in report["loads_ohms"].items():
            with self.subTest(load=load):
                self.assertLess(max(result["peak_node_error_v"]), 1e-4)
                self.assertGreater(result["forward_bias_reverse_on_points"], 0)
                self.assertGreater(result["omit_reverse_peak_collector_error_v"], .1)
                self.assertGreater(result["swapped_load_peak_collector_error_v"], .1)
