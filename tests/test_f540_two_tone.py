import unittest
from unittest.mock import patch

import numpy as np

from scripts.check_f540_two_tone import (TONES, check_other_topology, cutoff_from_magnitude,
                                        differences, phasors, read)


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

    def test_lowpass_capture_is_a_holdout_never_used_to_retune(self):
        t = np.arange(2500) / 100000 - .01252
        oscillation = np.exp(2j * np.pi * t[:, None] * TONES)

        def capture(gain):
            return np.column_stack((t, oscillation.real.sum(axis=1),
                                    (oscillation @ gain).real))

        hp = capture(np.array([.5, .98]))
        lp = capture(np.array([.7 - .2j, .1 - .3j]))
        expected_fc = 500 * np.sqrt(3)
        expected_lp = 1 / (1 + 1j * TONES / expected_fc)
        with patch("scripts.check_f540_two_tone.read", side_effect=[hp, lp]) as reader, \
             patch("scripts.check_f540_two_tone.ac_responses", return_value={
                 "unretuned_lp": expected_lp, "wrong_hp": 1 - expected_lp}) as spice, \
             patch("scripts.check_f540_two_tone.compiled_response",
                   return_value=(lambda f: expected_lp, "digest")):
            report = check_other_topology(b"first capture", b"second capture")

        self.assertEqual(reader.call_args_list[0].args, (b"first capture",))
        self.assertTrue(reader.call_args_list[1].kwargs["lowpass"])
        self.assertAlmostEqual(report["cutoff_from_highpass_only_hz"], expected_fc)
        self.assertIn("R1 in out 1000", spice.call_args.args[0]["unretuned_lp"])
        self.assertEqual(report["comparison_rows_lowpass"], [0, 2499])
        self.assertGreater(abs(report["spice_vs_measured"]["gain_db"][1]), 1)
        self.assertFalse(report["physical_gate_passed"])

    def test_requires_exact_lowpass_bytes_in_lowpass_mode(self):
        with self.assertRaisesRegex(ValueError, "exact F540 low-pass"):
            read(b"synthetic", lowpass=True)
