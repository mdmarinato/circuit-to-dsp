import unittest

import numpy as np

from scripts.check_f540_two_tone import TONES, cutoff_from_magnitude, differences, phasors, read


class TwoToneAuditTest(unittest.TestCase):
    def test_preserves_channel_direction_and_fits_dc_separately(self):
        t = np.arange(1250) / 100000 - .01252
        oscillation = np.exp(2j * np.pi * t[:, None] * TONES)
        expected = np.array([.4 * np.exp(1.1j), .98 * np.exp(.22j)])
        measured, residual = phasors(np.column_stack((t, 2. - oscillation.real.sum(axis=1),
                                                      .5 - np.real(oscillation @ expected))))
        np.testing.assert_allclose(measured, expected, atol=1e-13)
        np.testing.assert_allclose(residual, [0, 0], atol=1e-13)
        self.assertGreater(max(map(abs, differences(expected, 1 / measured)["phase_deg"])), 100)

    def test_rejects_nonpassive_calibration_and_unpinned_capture(self):
        for bad in (0, -1, 1, 1.01, float("nan")):
            with self.assertRaises(ValueError):
                cutoff_from_magnitude(500, bad)
        with self.assertRaisesRegex(ValueError, "exact F540"):
            read(b"time,channel a,channel b\n")
        t = np.arange(1250) / 100000
        with self.assertRaisesRegex(ValueError, "above 10 mV"):
            phasors(np.column_stack((t, np.zeros_like(t), np.ones_like(t))))
