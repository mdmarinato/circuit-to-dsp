"""Electrical and recognition checks for the editable Studio workflow."""

from unittest import TestCase

import numpy as np

from circuit2dsp.converter import analyze_netlist
from circuit2dsp.inspection_vector import part
from circuit2dsp.sketch_readings import reading
from circuit2dsp.small_print import alphabet, decode, tiny_pairs
from circuit2dsp.terminals import attach_terminals


class PerformanceConversionTests(TestCase):
    def test_visible_roles_and_ambiguous_mark(self):
        q = part("transistor", [0, 0, 30, 30], [(0, 15), (25, 0), (25, 30)])
        words = [
            {"text": name, "box": [x, y, x + 2, y + 2]}
            for name, x, y in [("B", 2, 14), ("C", 24, 2), ("E", 24, 27)]
        ]
        attach_terminals([q], words, [])
        self.assertEqual([p["role"] for p in q["pins"]], ["base", "collector", "emitter"])
        ic = part("IC", [0, 0, 30, 30], [(0, 10), (0, 15), (30, 15), (30, 25)])
        attach_terminals(
            [ic], [{"text": "3", "box": [1, 11, 3, 13]}, {"text": "2", "box": [28, 14, 30, 16]}], []
        )
        self.assertNotIn("role", ic["pins"][0])
        self.assertEqual(ic["pins"][2]["role"], "2")

    def test_bar_and_wiper(self):
        d = part("LED", [2, 0, 12, 8], [(7, 0), (7, 8)])
        r = part("potentiometer", [20, 3, 40, 9], [(20, 6), (40, 6)])
        attach_terminals([d, r], [], [[2, 8, 12, 8], [30, 8, 30, 20]])
        self.assertEqual(d["pins"][1]["role"], "cathode")
        self.assertEqual(r["pins"][2]["role"], "wiper")
        self.assertEqual(analyze_netlist(b"R1 in out 1k\nD1 out 0 DRED")["kind"], "diode_network")

    def test_engineering_units(self):
        self.assertAlmostEqual(reading("12kOhm")[1], 12000)
        self.assertAlmostEqual(reading("8µA")[1], 8e-6)
        self.assertIsNone(reading("8u"))

    def test_other_tiny_glyphs(self):
        size, glyphs = alphabet()[10]
        ink = np.zeros((12, 24))
        for n, ch in enumerate("47k"):
            x = round(n * 0.556 * size)
            ink[:, x : x + 12] = np.maximum(ink[:, x : x + 12], glyphs[ch])
        self.assertEqual(decode(ink[2:8, :13], "")[0][0], "47k")

    def test_small_print_keeps_leading_digits_and_existing_readings(self):
        from PIL import Image

        ink = np.zeros((60, 100))
        for x, word, phase in [(20, "R4", 0), (37, "18k", 0.5)]:
            size, glyphs = alphabet(phase)[6]
            for char in word:
                pos = round(x)
                ink[10:22, pos : pos + 12] = np.maximum(ink[10:22, pos : pos + 12], glyphs[char])
                x += size * (0.722 if char == "R" else 0.556)
        image = Image.fromarray((255 - ink).astype("uint8"))
        fields = {field: {"candidate": None, "readings": []} for field in ("id", "value")}
        parts = [{"kind": "R", "box": [17, 30, 52, 38], "fields": fields}]
        tiny_pairs(image, parts)
        self.assertEqual(fields["value"]["candidate"], "18k")
        fields["value"]["candidate"] = "8k"
        fields["id"]["candidate"] = None
        tiny_pairs(image, parts)
        self.assertIsNone(fields["id"]["candidate"])
        self.assertEqual(fields["value"]["candidate"], "8k")

    def test_feedback_and_reversed_pins(self):
        data = b"R1 in n 10k\nR2 n out 22k\nC1 n out 10n\nO1 out n 0"
        self.assertEqual(analyze_netlist(data)["kind"], "feedback_network")
        with self.assertRaises(ValueError):
            analyze_netlist(data.replace(b"out n 0", b"out 0 n"))
