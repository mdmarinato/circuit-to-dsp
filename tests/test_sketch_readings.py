"""Pen marks can suggest a review without signing it."""

from unittest import TestCase
from unittest.mock import patch
import numpy as np
from circuit2dsp.sketch_readings import source_mark, suggest_readings, supports_token
from scripts.review_dc import template


class HintsTests(TestCase):
    def test_both_polarities_and_ambiguous_marks(self):
        pins = [{"point": [50, 0], "net": "W1"}, {"point": [50, 99], "net": "W2"}]
        source = {"kind": "source candidate", "box": [0, 0, 100, 100], "pins": pins, "index": 1}
        ink = np.zeros((100, 100), np.uint8)
        ink[25:29, 38:63] = 1
        ink[72:76, 38:63] = 1
        self.assertIsNone(source_mark(ink, source))
        ink[15:40, 48:52] = 1
        self.assertEqual(source_mark(ink, source)["first"], "W1")
        self.assertEqual(source_mark(ink[::-1], source)["first"], "W2")
        ink[61:86, 48:52] = 1
        self.assertIsNone(source_mark(ink, source))

    def test_ambiguous_digits_and_decimal_points(self):
        ink = np.zeros((40, 72), np.uint8)
        ink[4:34, 4:7] = 1
        ink[4:34, 40:55] = 1
        self.assertTrue(supports_token(ink, "10"))
        ink[4:7, 4:27] = 1
        ink[31:34, 4:27] = 1
        self.assertFalse(supports_token(ink, "10"))
        self.assertTrue(supports_token(ink, "20"))
        ink[30:34, 32:36] = 1
        self.assertTrue(supports_token(ink, "2.0"))
        ink[14:34, 32:36] = 1
        self.assertFalse(supports_token(ink, "2.0"))

    def test_hint_is_never_confirmation(self):
        ink = np.zeros((130, 130), np.uint8)
        shape = dict(kind="resistor", box=[40, 50, 85, 65], index=1)
        ink[9:26, 10:21] = 1
        ink[9:26, 28:36] = 1
        self.assertFalse(supports_token(ink, "2"))
        self.assertFalse(supports_token(ink, "2.0"))
        crops = [(ink, [40, 10, 85, 40], "")]
        for token in ["3k", "2k"]:
            with (
                patch("circuit2dsp.sketch_readings.captions", return_value=crops),
                patch("circuit2dsp.sketch_readings.read_strip", side_effect=[["2k"], [token]]),
            ):
                suggest_readings(ink, [shape])
            if token == "3k":
                self.assertNotIn("value_hint", shape)
        entry = template(dict(components=[shape], sha256="test", page=1))["parts"]["1"]
        self.assertEqual(entry["value_hint"]["value_si"], 2000)
        self.assertIsNone(entry["value"])
