"""From passive diagrams to pin graphs, OCR evidence and reviewed Vult."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np
import pdfplumber
from PIL import Image, ImageDraw, ImageFont, ImageOps

from circuit2dsp.converter import analyze_netlist
from scripts.passive_scan import geometry, prepare
from scripts.report_independent_scans import held_out_layouts, prepare_scan
from scripts.review_raster_rc import propose_scan, review, review_image

ROOT = Path(__file__).resolve().parents[1]


def ladder():
    image = Image.new('L', (540, 300), 255)
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=14)
    for idx, (x, res, cap) in enumerate([(96, '4.7k', '220n'), (305, '22k', '47n')], 1):
        draw.rectangle((x-15, 90, x+15, 102), outline=0, width=2)
        draw.text((x-9, 54), f'R{idx}', font=font, fill=0)
        draw.text((x-14, 70), res, font=font, fill=0)
        a = x+116
        draw.line((a, 96, a, 168), fill=0, width=2)
        for b in (168, 177):
            draw.line((a-13, b, a+13, b), fill=0, width=2)
        draw.line((a, 177, a, 237), fill=0, width=2)
        draw.text((a+17, 155), f'C{idx}', font=font, fill=0)
        draw.text((a+17, 172), cap, font=font, fill=0)
    for x, u in [(28, 81), (111, 290), (320, 500)]:
        draw.line((x, 96, u, 96), fill=0, width=2)
    draw.line((212, 237, 421, 237), fill=0, width=2)
    draw.line((421, 237, 421, 280), fill=0, width=2)
    return image


def automatic(path):
    return {"automatic": True, "pdf_sha256": sha256(path.read_bytes()).hexdigest()}


class PassiveScanTests(unittest.TestCase):
    def test_ladder_without_coordinates(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / 'ladder.png'
            ladder().save(path)
            report = propose_scan(path, automatic(path))
            draft = report["draft_review"]
            self.assertEqual(report["net_anchors"], {"in": [28,97], "out": [500,97],
                                                    "0": [422,280], "stage": [122,97]})
            with self.assertRaisesRegex(ValueError, "Confirm"):
                review(path, draft)
            netlist, source = review(path, dict(draft, confirmed=True))
            expected = "R1 in stage 4.7k\nR2 stage out 22k\nC1 stage 0 220n\nC2 out 0 47n\n"
            self.assertEqual(netlist, expected)
            self.assertEqual(source, analyze_netlist(expected.encode())["source"])
            edited = deepcopy(draft)
            edited["components"][2]["pins"][0]["net"] = "out"
            with self.assertRaisesRegex(ValueError, "wiring"):
                review(path, dict(edited, confirmed=True))

    def test_tilt_gradient_inverted_pdf_and_interrupted_wires(self):
        image = ladder()
        shade = np.linspace(.53, 1, image.width)
        photo = Image.fromarray((np.asarray(image) * shade).astype("uint8"))
        photo = photo.rotate(5, Image.Resampling.BICUBIC, fillcolor=255)
        aligned, meta = prepare(photo)
        self.assertAlmostEqual(meta["angle"], -5, delta=.35)
        self.assertEqual(len(geometry(aligned)["components"]), 4)
        with TemporaryDirectory() as folder:
            path = Path(folder) / "reverse.pdf"
            ImageOps.invert(image).save(path, resolution=144, quality=97)
            result = geometry(prepare(review_image(path, automatic(path)))[0])
            self.assertEqual(len(result["components"]), 4)
        for box in ((235,90,247,103), (208,200,217,212), (300,230,317,244)):
            opened = image.copy()
            ImageDraw.Draw(opened).rectangle(box, fill=255)
            with self.subTest(gap=box), self.assertRaises(ValueError):
                geometry(opened)

    def test_crossing_and_joined_kicad_rlc(self):
        with TemporaryDirectory() as folder:
            for variant in ("series_rlc", "series_rlc_joined"):
                with pdfplumber.open(ROOT / "fixtures/kicad" / (variant + ".pdf")) as pdf:
                    image = pdf.pages[0].to_image(resolution=144, antialias=True).original.convert("L")
                path = Path(folder) / "input.png"
                image.save(path)
                if variant.endswith("joined"):
                    with self.assertRaises(ValueError):
                        propose_scan(path, automatic(path))
                    continue
                report = propose_scan(path, automatic(path))
                parts = []
                for body, label, value in zip(report["components"], ["R1","L1","C1"], ["300","100m","100n"], strict=True):
                    self.assertEqual(body["kind"], label[0])
                    self.assertIn(body["fields"]["value"]["candidate"], (value, None))
                    parts.append({"id": label, "value": value,
                                  "pins": [p["candidate_paths"][0] for p in body["pins"]]})
                netlist, source = review(path, dict(automatic(path), confirmed=True, components=parts))
                expected = "R1 in stage 300\nL1 stage out 100m\nC1 out 0 100n\n"
                self.assertEqual(netlist, expected)
                self.assertEqual(source, analyze_netlist(expected.encode())["source"])

    def test_clipped_low_resolution_suffix(self):
        with TemporaryDirectory() as folder:
            _, image, selection, _, _, _ = list(held_out_layouts(compact=("33k","0.47u")))[1]
            path = Path(folder) / "suffix.pdf"
            annotation = prepare_scan(path, image, selection, 96, .65, .7)
            proposal = propose_scan(path, annotation)
            cap = next(body for body in proposal["components"] if body["kind"] == "C")
            self.assertEqual(cap["fields"]["value"]["candidate"], "0.47u")
