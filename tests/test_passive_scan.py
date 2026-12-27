"""From passive diagrams to pin graphs, OCR evidence and reviewed Vult."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np
import pdfplumber
from PIL import Image, ImageDraw, ImageFont, ImageOps

from circuit2dsp.converter import analyze_netlist
from scripts.passive_scan import corroborate_tight_values, geometry, prepare, withhold_conflicting_partial_refs
from scripts.check_factory_matrix import draw_forms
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
    def test_pass_low_scan_values_require_confirmed_wire_evidence(self):
        with TemporaryDirectory() as folder:
            forms=list(draw_forms(ROOT/"fixtures/kicad/rc.pdf"))[1:]
            for form,_,raw in forms:
                with self.subTest(form=form):
                    path=Path(folder)/("blind.pdf" if form=="raster_pdf" else "blind.jpg")
                    path.write_bytes(raw)
                    result=propose_scan(path,automatic(path))
                    self.assertEqual(result["status"],"needs_review")
                    draft=result["draft_review"]
                    with self.assertRaisesRegex(ValueError,"Confirm"):
                        review(path,draft)
                    netlist,source=review(path,dict(draft,confirmed=True))
                    self.assertEqual(netlist,"R1 in out 10k\nC1 out 0 100n\n")
                    self.assertEqual(source,analyze_netlist(netlist.encode())["source"])
                    self.assertTrue(any(r.get("pass")=="tight_value_geometry"
                        for part in result["components"] for r in part["fields"]["value"]["readings"]))

    def test_open_kicad_port_does_not_get_an_autofill_draft(self):
        with TemporaryDirectory() as folder:
            for form,_,raw in list(draw_forms(ROOT/"fixtures/kicad/high_pass_open.pdf"))[1:]:
                with self.subTest(form=form):
                    path=Path(folder)/("open.pdf" if form=="raster_pdf" else "open.jpg")
                    path.write_bytes(raw)
                    result=None
                    try:
                        result=propose_scan(path,automatic(path))
                    except ValueError as error:
                        self.assertRegex(str(error),r"wire|ports|ground|terminal|lead")
                    if result is not None:
                        self.assertNotIn("draft_review",result)

    @unittest.skipUnless(shutil.which("kicad-cli"), "Needs local KiCad for new value layouts")
    def test_blind_value_changes_on_the_same_pin_graph(self):
        original=(ROOT/"fixtures/kicad/rc.kicad_sch").read_bytes()
        with TemporaryDirectory() as folder:
            folder=Path(folder)
            for value in ("22k","47k"):
                schematic=folder/"unseen.kicad_sch"
                vector=folder/"unseen.pdf"
                schematic.write_bytes(original.replace(b'"10k"',f'"{value}"'.encode()).replace(b'"100n"',b'"220n"'))
                subprocess.run(["kicad-cli","sch","export","pdf","--output",str(vector),str(schematic)],
                               check=True,capture_output=True,timeout=30)
                for form,_,raw in list(draw_forms(vector))[1:]:
                    with self.subTest(value=value,form=form):
                        path=folder/("rotated-fields.pdf" if form=="raster_pdf" else "rotated-fields.jpg")
                        path.write_bytes(raw)
                        packet=propose_scan(path,automatic(path))["draft_review"]
                        deck,_=review(path,dict(packet,confirmed=True))
                        self.assertEqual(deck,f"R1 in out {value}\nC1 out 0 220n\n")

    def test_conflicting_tight_value_read_is_not_promoted(self):
        image=Image.new("L",(160,100),255)
        evidence={"candidate":None,"readings":[
            {"box":[40,20,60,38],"rotation":270,"raw":"47k","candidate":None}
        ]}
        report={"components":[{"kind":"R","box":[38,49,60,61],
                              "fields":{"id":{"candidate":"R2"},"value":evidence},
                              "pins":[{"candidate_paths":[{"net":"in"}]},{"candidate_paths":[{"net":"out"}]}]}]}
        conflicting=[{"raw":t,"candidate":t} for t in ("47k","47k","4.7k","47k")]
        with patch("scripts.passive_scan.read_field",side_effect=conflicting):
            corroborate_tight_values(image,report)
        self.assertIsNone(evidence["candidate"])

    def test_recheck_of_partial_rotated_reference_withholds_competing_id(self):
        image=Image.new("L",(160,100),255)
        ref={"candidate":"R41","readings":[
            {"box":[40,20,60,38],"rotation":270,"raw":"R41","candidate":"R41"}
        ]}
        report={"components":[{"kind":"R","fields":{"id":ref,"value":{"candidate":None}}}]}
        corroborated=[{"raw":text,"candidate":text} for text in ("R41","R1","R41","R1")]
        with patch("scripts.passive_scan.read_field",side_effect=corroborated):
            withhold_conflicting_partial_refs(image,report)
        self.assertIsNone(ref["candidate"])
        self.assertEqual({r["candidate"] for r in ref["readings"]},{"R1","R41"})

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
