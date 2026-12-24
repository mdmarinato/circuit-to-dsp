"""Exercise measured AC for a slow but bounded authored filter."""
from unittest import TestCase
from unittest.mock import patch

import numpy as np

from circuit2dsp.converter import analyze_netlist
from circuit2vult.validate import UnverifiedBlock, compare_filter, measured_ac_impulse
from scripts.report_rc_fidelity import SAMPLES, impulse


NOTCH = ".netlist\nR1 in out 130\nL1 out n 0.62\nC1 n 0 29u\n.end\n"
RC = ".netlist\nR1 in out 10k\nC1 out 0 100n\n.end\n"


class ACImpulseWindowTests(TestCase):
    def test_slow_ring_gets_a_longer_measured_capture(self):
        source = analyze_netlist(NOTCH.encode())["source"]
        with self.assertRaisesRegex(ValueError, "measurable tail"):
            impulse(source)
        measured = compare_filter("author-notch", NOTCH, source)
        self.assertTrue(measured.passou, measured.detalhes["errors"])
        self.assertEqual(measured.detalhes["samples"], 2 * SAMPLES)
        self.assertEqual(measured.detalhes["impulse_tail"]["window_samples"], 256)
        self.assertLessEqual(measured.detalhes["impulse_tail"]["peak_abs"], 1e-12)

    def test_ordinary_filter_keeps_default_capture(self):
        measured = compare_filter("ordinary", RC)
        self.assertTrue(measured.passou)
        self.assertEqual(measured.detalhes["samples"], SAMPLES)

    def test_slow_tail_still_blocks_at_cap(self):
        slow = NOTCH.replace("130", "3000")
        with self.assertRaisesRegex(UnverifiedBlock, "tail after 65536 frames"):
            compare_filter("too-slow", slow)

    def test_a_last_sample_zero_is_not_a_quiet_tail(self):
        calls = []

        def render(_source, stimulus):
            length = len(stimulus)
            calls.append(length)
            values = np.zeros(length)
            values[-2] = 1e-8 if length == SAMPLES else 0
            return values, "test"

        with patch("circuit2vult.validate.render_filter", side_effect=render):
            samples, kernel, peak = measured_ac_impulse("test")
        self.assertEqual(calls, [SAMPLES, 2 * SAMPLES])
        self.assertEqual((len(samples), kernel, peak), (2 * SAMPLES, "test", 0))
