"""Check guard behavior without loading a native plugin or generating media."""

import unittest

import numpy as np

from scripts.check_leveler_vst3_rate_controls import check_rates


class FakeLeveler:
    def __call__(self, values, rate, *, buffer_size, reset):
        assert buffer_size in (31, 127) and reset
        return values * np.float32(0.5) if rate == 48000 else values


class AlwaysPassthrough(FakeLeveler):
    def __call__(self, values, rate, **options):
        return values


class EraseNegativeZero(FakeLeveler):
    def __call__(self, values, rate, **options):
        result = super().__call__(values, rate, **options)
        if rate != 48000:
            result = np.where(result == 0, np.float32(0), result)
        return result


class LevelerRateControlTests(unittest.TestCase):
    def test_active_at_nominal_and_passthrough_at_boundary(self):
        cases = check_rates(FakeLeveler(), np)
        self.assertEqual([case["rate_hz"] for case in cases],
                         [48000, 48000, 44100, 44100, 96000, 96000, 48000, 48000])
        self.assertEqual([case["max_abs_delta"] for case in cases[2:6]], [0.] * 4)

    def test_reject_always_passthrough(self):
        with self.assertRaisesRegex(ValueError, r"48 kHz.*did not distinguish"):
            check_rates(AlwaysPassthrough(), np)

    def test_reject_signed_zero_mutation_even_when_numeric_values_compare_equal(self):
        with self.assertRaisesRegex(ValueError, r"44100 Hz.*did not preserve all float32 bits"):
            check_rates(EraseNegativeZero(), np)
