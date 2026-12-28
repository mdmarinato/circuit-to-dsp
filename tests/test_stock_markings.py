"""Component markings are crop-specific suggestions for review."""

import shutil
import subprocess
import unittest
from unittest.mock import patch

from PIL import Image, ImageDraw, ImageFont

from circuit2dsp.stock import part_key
from circuit2dsp.stock_markings import read_markings


def crop(text):
    image = Image.new("RGB", (370, 116), "#161617")
    ImageDraw.Draw(image).text((185, 58), text, font=ImageFont.load_default(54),
                               fill="ivory", anchor="mm")
    return image


class MarkingTests(unittest.TestCase):
    def recognize(self, mode, text, confidence=95):
        tsv = "".join(f"5\t1\t1\t1\t1\t1\t0\t0\t20\t20\t{confidence}\t{word}\n"
                      for word in text.split())
        with patch("circuit2dsp.stock_markings.subprocess.run") as run:
            run.return_value.stdout = tsv.encode()
            return read_markings(crop("sample"), mode)

    def test_preserve_suffix_and_original_ocr(self):
        for token, kind, value in [("TLO74CP", "IC", "TL074CP"), ("TL072A", "IC", "TL072A"),
                                   ("1N4148", "D", "1N4148"), ("NE555P", "IC", "NE555P")]:
            with self.subTest(token=token):
                row, = self.recognize("chip", token + " 2307")
                self.assertIn(token, row["evidence"])
                self.assertEqual((row["kind"], row["value"]), (kind, value))

    def test_mode_selects_scale(self):
        for mode, code, kind, expected in [
            ("smd", "104", "R", "100k"), ("smd", "1002", "R", "10k"),
            ("smd", "R47", "R", "0.47"), ("smd", "4R7", "R", "4.7"),
            ("capacitor", "104", "C", "100n"), ("capacitor", "472J", "C", "4.7n"),
        ]:
            with self.subTest(code=code):
                row, = self.recognize(mode, code)
                self.assertEqual(part_key(row["kind"], row["value"]), part_key(kind, expected))

    def test_uncertain_or_conflicting_markings(self):
        for mode, code in [("chip", "TL072 TL074"), ("chip", "1234"), ("chip", "TL07?"),
                           ("smd", "000"), ("smd", "01C"), ("smd", "103 4"),
                           ("capacitor", "1002"), ("capacitor", "104V"), ("capacitor", "108")]:
            with self.subTest(code=code):
                self.assertEqual(self.recognize(mode, code), [])
        self.assertEqual(self.recognize("smd", "103", confidence=20), [])
        self.assertEqual(read_markings(crop(""), "chip"), [])

    def test_ocr_timeout(self):
        with patch("circuit2dsp.stock_markings.subprocess.run",
                   side_effect=subprocess.TimeoutExpired("tesseract", 5)):
            with self.assertRaisesRegex(ValueError, "OCR unavailable"):
                read_markings(crop("104"), "capacitor")

    @unittest.skipUnless(shutil.which("tesseract"), "requires Tesseract with English data")
    def test_printed_dark_body(self):
        for mode, code, kind, value in [("chip", "TL074", "IC", "TL074"),
                                        ("chip", "1N4148", "D", "1N4148"),
                                        ("smd", "103", "R", "10k"),
                                        ("capacitor", "104K", "C", "100n")]:
            with self.subTest(code=code):
                row, = read_markings(crop(code), mode)
                self.assertEqual(part_key(row["kind"], row["value"]), part_key(kind, value))
