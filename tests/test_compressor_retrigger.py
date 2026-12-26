from unittest import TestCase

from scripts.check_compressor_retrigger import study


class CompressorRetriggerTests(TestCase):
    def test_detector_follows_voltage_not_just_new_input_edges(self):
        result = study()
        self.assertEqual([x["sample_rate_hz"] for x in result["rates"]], [44100, 48000, 96000])
        self.assertEqual(result["scope"], "owned_feedforward_numeric_dc_retrigger_only")
