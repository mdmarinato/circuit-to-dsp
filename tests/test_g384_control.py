"""Numerical control-series fixtures only; no audio input or playback."""
from importlib.util import find_spec
from pathlib import Path
from unittest import TestCase, skipUnless
from unittest.mock import patch

import numpy as np

from scripts.check_g384_control import FS, evaluate, measure


def synthetic_gain(duration, tau):
    onset, offset = int(FS * .2), int(FS * (.2 + duration))
    samples = np.zeros(FS * 30, dtype=np.float32)
    samples[onset:offset] = -10
    samples[offset:] = -10 * np.exp(-np.arange(len(samples)-offset)/(FS*tau))
    return samples


class G384ControlTest(TestCase):
    @skipUnless(find_spec("scipy"), "optional scipy control-container dependency")
    def test_matches_direction_and_rejects_fixed_rate(self):
        p = {"selection": [
            {"duration_s": .01, "path": "short", "sha256": "test"},
            {"duration_s": 1., "path": "long", "sha256": "test"},
        ]}
        with patch("scripts.check_g384_control.read_pinned", return_value=b"synthetic only"):
            for a, b, expected in ((.1, .8, "measured_signed_contrast"),
                                   (.2, .2, "contrast_not_supported"),
                                   (.8, .1, "contrast_not_supported")):
                with patch("scipy.io.wavfile.read",
                           side_effect=[(FS, synthetic_gain(.01, a)), (FS, synthetic_gain(1., b))]):
                    actual = evaluate(Path("."), p)
                    self.assertEqual(actual["status"], expected)

    def test_rejects_non_float32_nonfinite_and_absent_gain_event(self):
        good = synthetic_gain(.01, .1)
        self.assertGreater(measure(good, .01)["near_release_db"], 1)
        with self.assertRaisesRegex(ValueError, "float32"):
            measure(good.astype(np.float64), .01)
        with self.assertRaisesRegex(ValueError, "attenuation onset"):
            measure(np.zeros_like(good), .01)
        good[100] = np.nan
        with self.assertRaisesRegex(ValueError, "Non-finite"):
            measure(good, .01)
