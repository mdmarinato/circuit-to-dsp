import unittest

from scripts.check_compressor_v2_bias import LOWER, UPPER, VARIANTS, node, run


class CompressorV2BiasTests(unittest.TestCase):
    def test_published_columns_are_not_interchangeable(self):
        report = run()
        self.assertTrue(report["passed"])
        ross, dyna = (report["variants"][name] for name in ("ross", "dyna"))
        self.assertTrue(ross["nominal_within_printed_rounding"])
        self.assertFalse(dyna["nominal_within_printed_rounding"])
        self.assertGreater(dyna["additional_sink_for_exact_published_dc_a"], 7e-6)

    def test_nominal_divider_is_loaded_by_the_input_transistor_path(self):
        for load, _, _ in VARIANTS.values():
            self.assertLess(node(UPPER, LOWER, load), node(UPPER, LOWER, float("inf")))
            self.assertGreater(node(LOWER, UPPER, load) - node(UPPER, LOWER, load), 3)
