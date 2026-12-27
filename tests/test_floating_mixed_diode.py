from unittest import TestCase

from scripts.check_floating_mixed_diode import run


class FloatingMixedDiodeTest(TestCase):
    def test_loaded_floating_pair_uses_opposite_current_signs(self):
        report = run()
        self.assertEqual(report["samples"], 37)
        self.assertEqual(report["range_v"], [-0.9, 0.9])
        self.assertEqual(set(report["mutation_peak_difference_v"]), {
            "reversed_schottky", "grounded_branch", "omitted_output_load",
        })
