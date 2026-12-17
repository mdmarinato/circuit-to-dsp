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

    def test_source_unit_must_match_the_visible_mark(self):
        ink = np.zeros((34, 60), np.uint8)
        ink[3:31, 4:15] = ink[3:31, 24:43] = 1
        for mark, allowed in (("positive", "2V"), ("arrow tail", "2A")):
            for word in ("2V", "2A"):
                shape = dict(kind="source candidate", box=[20, 50, 60, 90])
                with (
                    self.subTest(mark=mark, word=word),
                    patch("circuit2dsp.sketch_readings.source_mark", return_value={"mark": mark}),
                    patch(
                        "circuit2dsp.sketch_readings.captions", return_value=[(ink, [0, 0, 60, 34], "")]
                    ),
                    patch("circuit2dsp.sketch_readings.read_strip", return_value=[word]),
                ):
                    suggest_readings(ink, [shape])
                    self.assertEqual("value_hint" in shape, word == allowed)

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

    def test_extended_units_are_a_fallback_only(self):
        ink = np.zeros((36, 96), np.uint8)
        for start in (4, 24, 44, 64):
            ink[4:30, start:start+12] = 1
        crops = [(ink, [4, 4, 80, 30], "")]
        for original, expected, passes in [("200k", 200000, 2), ("", 2, 4)]:
            shape = dict(kind="resistor", box=[20, 44, 65, 60])
            with (
                self.subTest(original=original),
                patch("circuit2dsp.sketch_readings.captions", return_value=crops),
                patch("circuit2dsp.sketch_readings.read_strip",
                      side_effect=[[original], [original], ["2Ohm"], ["2Ohm"]]) as reader,
            ):
                suggest_readings(ink, [shape])
                self.assertEqual(reader.call_count, passes)
                self.assertEqual(shape["value_hint"]["value_si"], expected)
                self.assertEqual(reader.call_args.kwargs["extended"], not original)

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

    def test_explicit_reactive_units_and_embedded_resistance(self):
        from circuit2dsp.sketch_readings import reading

        for text, kind, value in (
            (".47µF", "capacitor", 470e-9),
            (",5mH", "inductor", 0.0005),
            ("47OHMS", "resistor", 47),
            ("1M2", "resistor", 1200000),
            ("2MΩ", "resistor", 2000000),
            ("4n7F", "capacitor", 4.7e-9),
            ("3m3H", "inductor", 0.0033),
            ("2R2", "resistor", 2.2),
            ("4k7", "resistor", 4700),
            ("1,5kΩ", "resistor", 1500),
            ("10mV", "source candidate", 0.01),
            ("470nF", "capacitor", 470e-9),
            ("4.7µF", "capacitor", 4.7e-6),
            ("3uF", "capacitor", 3e-6),
            ("2mH", "inductor", 0.002),
        ):
            with self.subTest(text=text):
                parsed, number = reading(text)
                self.assertEqual(parsed, kind)
                self.assertAlmostEqual(number, value, places=14)
        for text in ("4M", "0H", "3.5", "uF", "1m", "6kF", "1R", "5..1V", "1.3.4Ω"):
            self.assertIsNone(reading(text))

    def test_omitted_leading_stroke_needs_independent_evidence(self):
        from circuit2dsp.sketch_readings import consensus

        ink = np.zeros((32, 64), np.uint8)
        ink[3:29, 3:6] = ink[3:29, 14:27] = ink[3:29, 32:48] = 1
        self.assertEqual(consensus(ink, "12V", "2V"), "12V")
        self.assertFalse(consensus(ink, "12V", "13V"))
        ink[3:29, 6:11] = 1
        self.assertFalse(consensus(ink, "12V", "2V"))
        ink[:, :12] = 0
        self.assertFalse(consensus(ink, "12V", "2V"))

    def test_leveling_keeps_box_and_rejects_conflicting_values(self):
        ink = np.zeros((30, 76), np.uint8)
        ink[3:27, 6:21] = ink[3:27, 32:48] = ink[3:27, 56:70] = 1
        box = [10, 15, 86, 45]
        for alternate in ("2uF", "3uF"):
            shape = dict(kind="capacitor", box=[30, 60, 66, 75])
            with (
                patch("circuit2dsp.sketch_readings.captions", return_value=[(ink, box, "")]),
                patch(
                    "circuit2dsp.sketch_readings.read_strip",
                    side_effect=[["2uF"], ["2uF"], [alternate], [alternate]],
                ),
            ):
                suggest_readings(ink, [shape], 7)
            if alternate == "2uF":
                self.assertEqual(shape["value_hint"]["box"], box)
                self.assertEqual(shape["value_hint"]["value_si"], 2e-6)
            else:
                self.assertNotIn("value_hint", shape)

    def test_separate_touching_voltage_only_with_two_converging_arms(self):
        import cv2
        from circuit2dsp.sketch_readings import separate_voltage

        ink = np.zeros((42, 78), np.uint8)
        cv2.line(ink, (5, 3), (5, 36), 1, 3)
        cv2.polylines(ink, [np.array([(18, 6), (35, 6), (18, 34), (55, 34)])], False, 1, 3)
        cv2.line(ink, (46, 7), (57, 36), 1, 3)
        self.assertIsNone(separate_voltage(ink))
        cv2.line(ink, (57, 36), (69, 7), 1, 3)
        source = ink.copy()
        digits = separate_voltage(ink)
        self.assertIsNotNone(digits)
        self.assertTrue(supports_token(digits, "12"))
        self.assertFalse(supports_token(digits, "1.2"))
        np.testing.assert_array_equal(ink, source)
        cv2.line(ink, (35, 14), (49, 14), 1, 3)
        self.assertIsNone(separate_voltage(ink))

    def test_speck_must_be_above_and_before_all_digits(self):
        ink = np.zeros((44, 48), np.uint8)
        ink[3:39, 12:31] = 1
        ink[4:6, 8:10] = 1
        self.assertTrue(supports_token(ink, "3"))
        self.assertFalse(supports_token(ink[::-1], "3"))
        ink[3:8, 6:10] = 1
        self.assertFalse(supports_token(ink, "3"))

    def test_touching_digits_need_one_thin_bridge(self):
        from circuit2dsp.sketch_readings import separate_digits

        ink = np.zeros((32, 50), np.uint8)
        ink[1:31, 2:20] = ink[1:31, 27:46] = 1
        ink[14:16, 20:27] = 1
        self.assertFalse(supports_token(ink, "22"))
        self.assertTrue(supports_token(separate_digits(ink), "22"))
        ink[5:15, 20:27] = 1
        self.assertIsNone(separate_digits(ink))

    def test_three_touching_digits_require_two_bridges_and_tall_strokes(self):
        from circuit2dsp.sketch_readings import separate_digits

        ink = np.zeros((32, 80), np.uint8)
        ink[1:31, 2:20] = ink[1:31, 27:46] = ink[1:31, 53:72] = 1
        ink[14:16, 20:27] = ink[19:21, 46:53] = 1
        self.assertTrue(supports_token(separate_digits(ink), "222"))
        ink[:12, 27:46] = 0
        self.assertIsNone(separate_digits(ink))
