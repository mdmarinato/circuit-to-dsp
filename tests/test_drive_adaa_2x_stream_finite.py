"""Negative controls for periodic stream qualification, not production DSP."""
import unittest
from unittest.mock import patch

from scripts import check_drive_adaa_2x_stream as stream


class TestPeriodicStreamFinite(unittest.TestCase):
    def test_identical_middle_nan_does_not_pass(self):
        original = stream.render

        def poison(lib, state, samples, pattern):
            output = original(lib, state, samples, pattern)
            # Every repeated active render gets the same NaN; silence stays intact.
            if len(samples) > stream.N:
                output[-stream.N // 2] = float("nan")
            return output

        with patch.object(stream, "render", side_effect=poison):
            with self.assertRaisesRegex(ValueError, "Active partition.*expected finite"):
                stream.check()

    def test_periodic_reference_must_have_expected_shape(self):
        original = stream.periodic_target

        def short_reference(lib, probe):
            return original(lib, probe)[:-1]

        with patch.object(stream, "periodic_target", side_effect=short_reference):
            with self.assertRaisesRegex(ValueError, "Periodic target.*shape"):
                stream.check()
