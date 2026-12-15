"""Exercise photo inspection with independent pen strokes and deliberate opens."""

import json
from unittest import TestCase

import numpy as np
from PIL import Image, ImageDraw

from circuit2dsp.inspection_raster import raster_report
from circuit2dsp.sketch_wires import sketch_graph


def divider(angle=0, broken=False):
    image = Image.new("RGB", (760, 520), (235, 225, 175))
    draw = ImageDraw.Draw(image)
    ink = (118, 22, 55)
    for y in range(0, 520, 30):
        draw.line([(0, y), (759, y)], fill=(213, 211, 166), width=1)

    def line(*points):
        draw.line(points, fill=ink, width=4, joint="curve")

    line(
        (148, 210),
        (150, 102),
        (300, 100),
        (307, 82),
        (323, 117),
        (337, 82),
        (353, 117),
        (367, 80),
        (386, 119),
        (396, 101),
        (581, 101),
    )
    line(
        (581, 101),
        (580, 211),
        (563, 218),
        (597, 235),
        (563, 251),
        (595, 265),
        (564, 283),
        (597, 299),
        (580, 308),
        (578, 410),
        (149, 409),
        (148, 310),
    )
    draw.ellipse((98, 210, 198, 310), outline=ink, width=4)
    line((134, 240), (162, 240))
    line((148, 228), (148, 252))
    line((135, 280), (161, 280))
    if broken:
        draw.rectangle((480, 92, 488, 110), fill=(235, 225, 175))
    paper = np.asarray(image) * np.linspace(0.59, 1, 760)[None, :, None]
    return Image.fromarray(paper.astype("uint8")).rotate(
        angle, Image.Resampling.BICUBIC, fillcolor=(213, 199, 155)
    )


class SketchTests(TestCase):
    def test_monochrome_sketch_requires_marked_source_and_preserves_opens(self):
        from circuit2dsp.inspection_raster import graph_signature, ink_only_sketch

        for broken in (False, True):
            image = divider(0, broken).convert("L").point(lambda x: 255 if x > 100 else 0)
            report = raster_report(image, ocr=False)
            self.assertEqual(report["mode"], "pen strokes")
            self.assertEqual(graph_signature(report) is None, broken)
            self.assertEqual(bool(report["possible_gaps"]), broken)
            ImageDraw.Draw(image).rectangle((120, 225, 175, 290), fill=255)
            self.assertIsNone(ink_only_sketch(image))

    def test_tilted_divider(self):
        for angle in (-17, 0, 14):
            with self.subTest(angle=angle):
                graph = raster_report(divider(angle), ocr=False)
                self.assertEqual(graph["mode"], "pen strokes")
                self.assertCountEqual(
                    [s["kind"] for s in graph["components"]],
                    ["resistor", "resistor", "source candidate"],
                )
                pairs = [{p["net"] for p in item["pins"]} for item in graph["components"]]
                self.assertTrue(all(None not in pair and len(pair) == 2 for pair in pairs))
                self.assertEqual(len(set.union(*pairs)), 3)
                self.assertFalse(set.intersection(*pairs))
                self.assertFalse(graph["possible_gaps"])
                json.dumps(graph, allow_nan=False)

    def test_gap_in_sloping_lead(self):
        graph = raster_report(divider(12, True), ocr=False)
        self.assertEqual(len({p["net"] for item in graph["components"] for p in item["pins"]}), 4)
        self.assertTrue(graph["possible_gaps"])

    def test_projected_divider_preserves_open_pin(self):
        import cv2
        from circuit2dsp.inspection_raster import graph_signature

        source = np.float32([[0, 0], [760, 0], [760, 520], [0, 520]])
        target = np.float32([[76, 0], [684, 0], [760, 520], [0, 520]])
        transform = cv2.getPerspectiveTransform(source, target)
        for broken in (False, True):
            image = divider(broken=broken)
            array = cv2.warpPerspective(
                np.asarray(image), transform, image.size, borderValue=(210, 211, 166)
            )
            report = raster_report(Image.fromarray(array), ocr=False)
            self.assertEqual(bool(report["possible_gaps"]), broken)
            self.assertEqual(graph_signature(report) is None, broken)
            if not broken:
                self.assertEqual(graph_signature(report)[1], ((0, 1), (0, 2), (1, 2)))

    def test_crossing_preserves_pin_groups_or_withholds_ambiguous_routes(self):
        for dot, end, expected in (
            (False, (120, 220), "crossing"),
            (True, (120, 220), "junction"),
            (False, (200, 190), "ambiguous crossing"),
        ):
            with self.subTest(expected=expected):
                image = Image.new("L", (250, 250))
                draw = ImageDraw.Draw(image)
                parts = []
                for x, y in [(20, 120), (220, 120), (120, 20), end]:
                    draw.line(((120, 120), (x, y)), fill=1, width=3)
                    parts.append(
                        dict(shape=True, box=[x - 5, y - 5, x + 5, y + 5], pins=[{"point": [x, y]}])
                    )
                if dot:
                    draw.ellipse((112, 112, 128, 128), fill=1)
                graph = sketch_graph(np.asarray(image), parts)
                self.assertEqual([c["type"] for c in graph["contacts"]], [expected])
                left, right, top, bottom = [p["pins"][0]["net"] for p in parts]
                if expected == "ambiguous crossing":
                    self.assertEqual({left, right, top, bottom}, {None})
                else:
                    self.assertIsNotNone(left)
                    self.assertIsNotNone(top)
                    self.assertEqual(left, right)
                    self.assertEqual(top, bottom)
                    self.assertEqual(left == top, dot)

    def test_pen_crossing(self):
        for dot in (False, True):
            with self.subTest(dot=dot):
                image = Image.new("L", (240, 240))
                draw = ImageDraw.Draw(image)
                draw.line([(20, 90), (220, 150)], fill=1, width=4)
                draw.line([(150, 20), (90, 220)], fill=1, width=4)
                if dot:
                    draw.ellipse((110, 110, 130, 130), fill=1)
                graph = sketch_graph(np.asarray(image), [])
                self.assertEqual(len({w["net"] for w in graph["wires"]}), 1 if dot else 2)
                self.assertEqual(
                    [pt["type"] for pt in graph["contacts"]], ["junction" if dot else "crossing"]
                )

    def test_review_rebuilds_observed_wires(self):
        from copy import deepcopy

        from scripts.review_dc import deck, reconstruct, template

        report = raster_report(divider(14), ocr=False)
        report.update(page=1, sha256="drawing")
        for index, item in enumerate(report["components"], 1):
            item["index"] = index
        review = template(report)
        for key, record in review["parts"].items():
            if record["kind"] == "source candidate":
                first, second = sorted(record["pins"], key=lambda pin: pin["point"][1])
                record.update(name="V1", value=12, first=first["net"])
                review["ground"] = second["net"]
                source = key
            else:
                record.update(name="R" + key, value=1000)
        rows = reconstruct(report, review)
        self.assertEqual(len(rows), 3)
        self.assertIn(".op\n.end", deck(rows))
        self.assertEqual(next(row for row in rows if row[0] == "V1")[2], "0")
        self.assertNotIn("netlist", report)
        for key, value in (
            ("value", float("nan")),
            ("name", "V1\n.end"),
            ("first", None),
            ("pins", []),
        ):
            invalid = deepcopy(review)
            invalid["parts"][source][key] = value
            with self.assertRaises(ValueError):
                reconstruct(report, invalid)
        for key, value in (("parts", {}), ("sha256", "stale"), ("page", 2), ("ground", None)):
            with self.assertRaises(ValueError):
                reconstruct(report, {**review, key: value})
        report["possible_gaps"] = [{"point": [1, 2]}]
        with self.assertRaises(ValueError):
            reconstruct(report, review)

    def test_reviewed_divider_in_ngspice(self):
        import ctypes
        from ctypes.util import find_library

        from scripts.check_sketch_networks import simulate
        from scripts.review_dc import reconstruct, template

        library = find_library("ngspice")
        if not library:
            self.skipTest("This comparison needs libngspice.")
        report = raster_report(divider(-17), ocr=False)
        report.update(page=1, sha256="divider")
        for index, item in enumerate(report["components"], 1):
            item["index"] = index
        review = template(report)
        for key, record in review["parts"].items():
            if record["kind"] == "source candidate":
                high, low = sorted(record["pins"], key=lambda pin: pin["point"][1])
                record.update(name="V1", value=9, first=high["net"])
                review["ground"] = low["net"]
            else:
                top = sum(p["point"][1] for p in record["pins"]) / 2 < 190
                record.update(name="R" + key, value=2000 if top else 1000)
        rows = reconstruct(report, review)
        (probe,) = {node for _, a, b, _ in rows for node in (a, b)} - {"0", high["net"]}
        spice = ctypes.CDLL(library)
        spice.ngSpice_Init(*([None] * 7))
        self.assertAlmostEqual(simulate(spice, rows, {"out": probe})["out"], 3.0, places=6)

    def test_reject_floating_or_conflicting_sources(self):
        from scripts.review_dc import reconstruct, template

        report = {
            "sha256": "test",
            "page": 1,
            "possible_gaps": [],
            "wires": [{"net": "W1"}, {"net": "W2"}],
            "components": [
                {"index": i, "kind": "source candidate", "pins": [{"net": "W1"}, {"net": "W2"}]}
                for i in (1, 2)
            ],
        }
        for prefix in ("V", "I"):
            review = template(report)
            review["ground"] = "W2"
            for key, record in review["parts"].items():
                record.update(name=prefix + key, value=1, first="W1")
            with self.assertRaises(ValueError):
                reconstruct(report, review)

    def test_ocr_leveling_preserves_original_coordinates(self):
        from circuit2dsp.inspection_sketch import level_text, restore_box

        ink = np.zeros((220, 300), np.uint8)
        # A sloped caption is read horizontally, then mapped back to its page.
        for x in range(70, 146):
            ink[50 + x // 4 : 55 + x // 4, x] = 1
        level, inverse = level_text(ink, [[20, 55, 260, 115], [180, 35, 150, 155]])
        rows, cols = np.nonzero(level)
        self.assertLess(np.ptp(rows), 8)
        a, b, c, d = restore_box(
            [cols.min(), rows.min(), cols.max() + 1, rows.max() + 1], inverse, ink.shape
        )
        self.assertTrue(a <= 70 and b <= 67 and c >= 145 and d >= 90)
        self.assertIsNone(level_text(ink, [[0, 55, 50, 65]])[1])
