import importlib.util
import unittest

from PIL import Image, ImageDraw

from circuit2dsp.scan_terminals import find_opamp_terminals


@unittest.skipUnless(importlib.util.find_spec("cv2"), "requires OpenCV")
class ScanTerminalTests(unittest.TestCase):
    def test_an_output_candidate_requires_visible_ink_beyond_the_symbol(self):
        scan = Image.new("L", (220, 160), 255)
        draw = ImageDraw.Draw(scan)
        draw.polygon([(80, 50), (136, 74), (80, 98)], outline=0, width=2)
        draw.line((42, 59, 80, 59), fill=0, width=2)
        draw.line((42, 89, 80, 89), fill=0, width=2)
        [symbol] = find_opamp_terminals(scan)
        self.assertEqual(set(symbol["terminals"]), {"upper", "lower"})

        draw.line((136, 74, 175, 74), fill=0, width=2)
        [symbol] = find_opamp_terminals(scan)
        self.assertEqual(set(symbol["terminals"]), {"upper", "lower", "output"})

    def test_blank_scan_has_no_candidates(self):
        self.assertEqual(find_opamp_terminals(Image.new("L", (220, 160), 255)), [])
