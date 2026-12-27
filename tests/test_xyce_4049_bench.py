"""Coverage for the numerical crossing logic and the byte-pin boundary."""
from unittest import TestCase

import numpy as np

from scripts.check_xyce_4049_oscillator import adapted, metrics


class Xyce4049BenchTest(TestCase):
    def test_clean_numeric_rail_transitions_are_counted(self):
        t = np.arange(501)*1e-6
        signal = np.full(len(t), .1)
        signal[150:250] = 4.9
        signal[350:450] = 4.9
        x = metrics(t, signal)
        self.assertEqual(x["steady_rises"], 2)
        self.assertAlmostEqual(x["frequency_hz"], 5000)
        self.assertAlmostEqual(x["duty"], .5)
        dc = metrics(t, np.full(len(t), 2.1))
        self.assertEqual(dc["steady_rises"], 0)
        self.assertNotIn("frequency_hz", dc)

    def test_incomplete_or_nonfinite_traces_and_unpinned_decks_are_refused(self):
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            adapted(b"Unpinned deck\n.end\n", uic=True)
        t = np.arange(401)*1e-6
        with self.assertRaisesRegex(ValueError, "500"):
            metrics(t, np.zeros(len(t)))
        t = np.arange(501)*1e-6
        t[0] = -np.inf
        with self.assertRaisesRegex(ValueError, "finite"):
            metrics(t, np.zeros(len(t)))
