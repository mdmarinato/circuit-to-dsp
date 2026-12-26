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

    def test_bias_does_not_change_subsequent_multivector_output(self):
        from scripts.spice_decks import diode_traces

        run()
        net = ".netlist\nR1 in out 10k\nD1 out 0 DSI\n.end"
        _, _, audio = diode_traces(net, [0., .1, 0.], 48000)
        self.assertEqual(len(audio), 3)
        self.assertGreater(audio[1], 0.)
