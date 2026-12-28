"""Synthetic controls for resistor photo suggestions, independent of OCR."""

from io import BytesIO
import unittest

from PIL import Image, ImageDraw

from circuit2dsp.stock_bands import read_bands


def resistor(colors, body="#e8c995"):
    image = Image.new("RGB", (360, 132), "white")
    draw = ImageDraw.Draw(image)
    draw.line((0, 66, 359, 66), fill="gray", width=7)
    draw.rounded_rectangle((27, 20, 333, 112), radius=30, fill=body)
    for x, color in zip([65, 115, 165, 215, 265, 300], colors):
        draw.rectangle((x, 20, x + 15, 112), fill=color)
    return image


class BandTests(unittest.TestCase):
    def test_four_bands_jpeg_and_reversed(self):
        photo = resistor(["#804020", "black", "orange", "#c6a133"])
        data = BytesIO()
        photo.save(data, "JPEG", quality=80)
        for image in (Image.open(data), photo.transpose(Image.Transpose.FLIP_LEFT_RIGHT)):
            result, = read_bands(image)
            self.assertEqual(result["kind"], "R")
            self.assertEqual(result["value"], "10000")
            self.assertIn("brown black orange gold", result["evidence"])

    def test_five_bands_preserve_both_directions(self):
        photo = resistor(["red", "red", "black", "red", "#804020"], body="#8ac6e5")
        self.assertEqual([r["value"] for r in read_bands(photo)], ["22000", "12000"])

    def test_fractional_multiplier(self):
        result, = read_bands(resistor(["yellow", "#800080", "gold", "gold"]))
        self.assertEqual(result["value"], "4.7")

    def test_missing_extra_or_impossible_bands(self):
        for colors in [[], ["red", "black", "orange"], ["black", "black", "orange", "gold"],
                       ["red", "black", "orange", "gold", "brown", "red"]]:
            with self.subTest(colors=colors):
                self.assertEqual(read_bands(resistor(colors)), [])
        self.assertEqual(read_bands(Image.new("RGB", (8, 8))), [])
