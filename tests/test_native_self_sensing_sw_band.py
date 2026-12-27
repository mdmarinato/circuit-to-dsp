"""Bounded offline voltage and delay tests; no waveform is written."""

import unittest

import numpy as np

from circuit2vult.native_self_sensing_sw_band import (
    DELAY_OUTPUT_SAMPLES, HALF, OVERSAMPLE, VoltageIntegral, fir, probe,
)
from scripts.check_self_sensing_sw_band import AUTHORED, measure, oracle

PARAMETERS = (7.7, 17000, 73e-9, 270, 6e6, 2.5, 4.7)


class BandTest(unittest.TestCase):
    def test_delay_is_measurable_on_the_impulse_and_initial_voltage_is_dc(self):
        taps = fir()
        self.assertAlmostEqual(np.sum(taps), 1., places=13)
        np.testing.assert_array_equal(taps, taps[::-1])
        self.assertAlmostEqual(np.dot(np.arange(taps.size), taps) / OVERSAMPLE,
                               DELAY_OUTPUT_SAMPLES, places=13)
        net = VoltageIntegral.from_source(AUTHORED)
        centers = np.arange(-20, -1) / 48000.
        np.testing.assert_allclose(net.centered_mean(centers, 1 / 48000.), .7, atol=1e-12)
        for mode in ("fir", "mean", "underfilter"):
            self.assertEqual(probe(AUTHORED, 48000, 67, mode=mode).shape, (67,))
        self.assertEqual(HALF, 32 * OVERSAMPLE)

    def test_exact_integral_crosses_two_thresholds_without_skipping_dwell(self):
        network = VoltageIntegral.from_source(AUTHORED)
        period, spectrum = oracle(*PARAMETERS, 262144)
        # Both intervals contain a first close and reopen, with different
        # non-event boundaries. Their weighted sum equals the merged integral.
        a = network.first_close - .25 * network.discharge
        b = network.first_close + 1.25 * network.discharge
        c = a + 2 * period
        x = float(network.centered_mean((a+b)/2, b-a))
        y = float(network.centered_mean((b+c)/2, c-b))
        merged = float(network.centered_mean((a+c)/2, c-a))
        self.assertAlmostEqual((x * (b-a) + y * (c-b)) / (c-a), merged, places=12)
        late = network.first_close + 20 * period
        self.assertAlmostEqual(float(network.centered_mean(late, period)), spectrum[0].real, places=8)

    def test_authored_narrow_dwell_falsifies_underfilter_and_mean_only(self):
        for row in measure("authored", AUTHORED, PARAMETERS):
            self.assertLessEqual(row["oracle_refinement_peak_v"], 1e-5)
            self.assertLessEqual(row["passband_loss_rms_db"], -43)
            self.assertLessEqual(row["fir_alias_dbc"], -65)
            self.assertGreater(row["underfilter_alias_dbc"], -65)
            self.assertGreater(row["mean_alias_dbc"], -65)

    def test_bounds_and_load_rejection(self):
        for raw, rate, count in (
                (AUTHORED, 22050, 16), (AUTHORED, 48000, 8193),
                (AUTHORED.replace(b"73n", b"1n"), 48000, 16),
                (AUTHORED.replace(b".end", b"RL n 0 1k\n.end"), 48000, 16)):
            with self.subTest(rate=rate, count=count), self.assertRaises(ValueError):
                probe(raw, rate, count)
