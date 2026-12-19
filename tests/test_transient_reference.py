"""Independent checks on the transient bench used for nonlinear circuits."""

from unittest import TestCase

import numpy as np

from scripts.spice_decks import diode_traces


class TransientReferenceTests(TestCase):
    def test_zero_bias_ramp_and_hold_against_closed_form_rc(self):
        # The ramp ends at one millisecond. After that the capacitor
        # approaches the final voltage exponentially with tau = 100 us.
        deck = ".netlist\nR1 in out 1k\nC1 out 0 100n\n.end"
        t = np.arange(97) / 48000
        tau, duration = 1e-4, 1e-3
        drive = np.minimum(t / duration, 1)
        expected = drive - tau / duration * (1 - np.exp(-np.minimum(t, duration) / tau)) * np.exp(
            -np.maximum(t - duration, 0) / tau
        )
        for polarity in (1, -1):
            x, y, trace = diode_traces(deck, polarity * drive, 48000, sweep=False)
            self.assertIsNone(x)
            self.assertIsNone(y)
            np.testing.assert_allclose(trace, polarity * expected, atol=1e-6, rtol=0)

    def test_invalid_or_biased_stimuli_are_not_simulated(self):
        for samples in ([], [0], [0, np.nan], [0, np.inf], [1, 0], [[0], [1]]):
            with self.subTest(samples=samples), self.assertRaises(ValueError):
                diode_traces("", samples, 48000, sweep=False)
