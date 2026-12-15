import hashlib
from importlib.util import find_spec
from io import BytesIO
import json
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

import pdfplumber
from unittest import TestCase, skipUnless
from unittest.mock import patch

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFont, ImageOps

from circuit2dsp.circuit_graph import parse_netlist
from circuit2dsp.converter import ROOT, analyze, analyze_netlist
from scripts.check_degraded_scans import prepare_scan
from test_vector_topology import vector_fixture
from scripts.review_raster_rc import (
    candidate_paths,
    coarse_word,
    recover_coarse_pair,
    recover_clipped_suffix,
    resolve_suffix,
    has_decimal_ink,
    crosscheck_native_field,
    field_options,
    propose_scan,
    review_image,
    read_source_label,
    retry_unresolved_fields,
    review,
    suggest_fields,
    suggest_pins,
)


FIXTURES = ROOT / "fixtures/raster"


def draw_labeled_rc(labels, font_size):
    image = Image.new("L", (430, 250), 255)
    draw = ImageDraw.Draw(image)
    draw.rectangle((121, 94, 153, 106), outline=0, width=2)
    for path in (((50, 100), (121, 100)), ((153, 100), (317, 100)), ((255, 100), (255, 148)),
                 ((242, 148), (268, 148)), ((242, 157), (268, 157)), ((255, 157), (255, 210))):
        draw.line(path, fill=0, width=2)
    font = ImageFont.load_default(size=font_size)
    for position, text in labels:
        draw.text(position, text, font=font, fill=0)
    return image


class RasterReviewTests(TestCase):
    def setUp(self):
        self.annotation = json.loads((FIXTURES / "high_pass_scan_review.json").read_text())

    @skipUnless(find_spec("cv2") and shutil.which("tesseract"), "proposal tools are optional")
    def test_dark_background_preserves_labels_and_open_wire(self):
        cases = (("high_pass_scan", "high_pass"), ("low_pass_scan", "rc_mono_no_popups"),
                 ("high_pass_open_scan", None))
        with TemporaryDirectory() as directory:
            for name, reference in cases:
                pdf = FIXTURES / (name + ".pdf")
                annotation = dict(self.annotation, pdf_sha256=hashlib.sha256(pdf.read_bytes()).hexdigest())
                original = review_image(pdf, annotation)
                for extension in ("png", "jpg"):
                    with self.subTest(name=name, extension=extension):
                        path = Path(directory) / ("dark." + extension)
                        ImageOps.invert(original).save(path, quality=90)
                        packet = dict(annotation, pdf_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
                        report = propose_scan(path, packet)
                        if not reference:
                            self.assertNotIn("draft_review", report)
                            continue
                        draft = report["draft_review"]
                        self.assertFalse(draft["confirmed"])
                        _, source = review(path, {**draft, "confirmed": True})
                        expected = analyze(ROOT / "fixtures/kicad" / (reference + ".pdf"))
                        self.assertEqual(source, expected["source"])

    def test_dark_border_alone_does_not_reverse_polarity(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "border.png"
            image = ImageOps.expand(Image.new("L", (100, 100), 255), border=5, fill=0)
            image.save(path)
            packet = {"pdf_sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
            self.assertEqual(review_image(path, packet).tobytes(), image.tobytes())

    @skipUnless(find_spec("cv2") and shutil.which("tesseract"), "proposal tools are optional")
    def test_faded_jpeg_preserves_labels_and_open_wire(self):
        with TemporaryDirectory() as directory:
            for opened in (False, True):
                pdf = FIXTURES / ("high_pass_open_scan.pdf" if opened else "high_pass_scan.pdf")
                annotation = dict(self.annotation, pdf_sha256=hashlib.sha256(pdf.read_bytes()).hexdigest())
                image = review_image(pdf, annotation)
                photo = Path(directory) / "faded.jpg"
                ImageEnhance.Contrast(image).enhance(.28).save(photo, quality=82)
                annotation["pdf_sha256"] = hashlib.sha256(photo.read_bytes()).hexdigest()
                proposal = propose_scan(photo, annotation)
                self.assertEqual("draft_review" in proposal, not opened)
                if not opened:
                    draft = proposal["draft_review"]
                    self.assertFalse(draft["confirmed"])
                    _, source = review(photo, {**draft, "confirmed": True})
                    self.assertEqual(source, analyze(ROOT / "fixtures/kicad/high_pass.pdf")["source"])

    @skipUnless(find_spec("cv2") and shutil.which("tesseract"), "proposal tools are optional")
    def test_changed_suffix_and_decimal_are_read_or_withheld(self):
        from scripts.report_independent_scans import held_out_layouts

        with TemporaryDirectory() as directory:
            cases = held_out_layouts(rotated=("8.2k", "150m"), compact=("33k", "0.47u"))
            for name, image, selection, pins, values, blocked in cases:
                if blocked:
                    continue
                scan = Path(directory) / (name + ".pdf")
                annotation = prepare_scan(scan, image, selection, 72, 0.65, 0.7)
                report = propose_scan(scan, annotation)
                self.assertEqual(len(report["components"]), 2)
                for part in report["components"]:
                    expected = values[part["kind"] + "1"]
                    self.assertIn(part["fields"]["value"]["candidate"], (None, expected))
                if draft := report.get("draft_review"):
                    self.assertFalse(draft["confirmed"])
                    _, source = review(scan, {**draft, "confirmed": True})
                    net = "\n".join(f"{ref} {' '.join(nodes)} {values[ref]}" for ref, nodes in pins.items())
                    self.assertEqual(source, analyze_netlist(net.encode())["source"])

    @skipUnless(find_spec("cv2"), "OpenCV is optional")
    def test_clipped_unit_requires_an_isolated_decimal_and_new_ink(self):
        for dot, ink, other, expected in (
            (True, True, "1.2meg", "1.2meg"),
            (False, True, "1.2meg", None),
            (True, False, "1.2meg", None),
            (True, True, "1.2m", None),
        ):
            image = Image.new("L", (52, 24), 255)
            draw = ImageDraw.Draw(image)
            for x in (6, 20):
                draw.rectangle((x, 5, x+4, 16), fill=0)
            if dot:
                draw.rectangle((14, 15, 15, 16), fill=0)
            draw.rectangle((29, 7, 35 if ink else 29, 16), fill=0)
            field = {"candidate": None, "readings": [{"box": [4, 3, 30, 18], "raw": "1.2"}]}
            checks = [{"candidate": "1.2meg"}, {"candidate": other}]
            with self.subTest(dot=dot, ink=ink, other=other), patch(
                "scripts.review_raster_rc.read_field", side_effect=checks
            ):
                recover_clipped_suffix(image, [{"kind": "R", "fields": {"value": field}}])
                self.assertEqual(field["candidate"], expected)

    def test_suffix_tie_requires_both_thresholds_and_source_support(self):
        box = (2, 2, 38, 18)
        match = {"candidate": "150n", "box": box}
        for disagree, supported in ((False, True), (True, True), (False, False)):
            readings = [match, {**match, "pass": "native_value"}] if supported else [match]
            attempts = [{"candidate": "150n"}] * 5 + [{"candidate": "150m" if disagree else "150n"}]
            with patch("scripts.review_raster_rc.read_source_label", side_effect=attempts):
                token = resolve_suffix(None, (40, 20), box, 0, field_options("C", "value"),
                                       {"readings": readings}, {"150n": {5}, "150m": {3}})
                self.assertEqual(token, "150n" if supported and not disagree else None)

    @skipUnless(find_spec("cv2"), "OpenCV is optional")
    def test_decimal_mark_must_be_separate_from_an_upper_stroke(self):
        image = Image.new("L", (30, 16), 255)
        draw = ImageDraw.Draw(image)
        for x in (3, 21):
            draw.rectangle((x, 2, x + 4, 13), fill=0)
        draw.rectangle((13, 12, 14, 13), fill=0)
        self.assertTrue(has_decimal_ink(image, (0, 0, 30, 16), isolated=True))
        draw.rectangle((12, 2, 16, 7), fill=0)
        self.assertFalse(has_decimal_ink(image, (0, 0, 30, 16), isolated=True))

    def test_coarse_values_require_distinct_scales_and_preserve_decimals(self):
        image = Image.new("L", (40, 20), 255)
        cases = [
            (["150m", None, "150n", None, None, "150n"], None),
            (["150n", "150n", None, None, "150m", "150m"], None),
            (["68k", "68k", None, "6.8k", None, None], None),
            (["022u"] * 6, None),
            (["022u", "0.22u", "0.22u", "0.22u", "022u", "022u"], "0.22u"),
        ]
        for tokens, expected in cases:
            readings = [{"raw": token or "", "candidate": token} for token in tokens]
            evidence = {"readings": []}
            with self.subTest(tokens=tokens), patch(
                "scripts.review_raster_rc.recognize_label", side_effect=readings
            ), patch("scripts.review_raster_rc.has_decimal_ink", return_value=False):
                actual = coarse_word(image, image, (2, 2, 38, 18), 0, "C", "value", evidence)
                self.assertEqual(actual, expected)
                self.assertEqual([item["scale"] for item in evidence["readings"]], [3, 4, 5] * 2)

    def test_coarse_pair_never_overwrites_a_conflicting_reference(self):
        image = Image.new("L", (60, 40), 255)
        fields = {"id": {"candidate": "R2"}, "value": {"candidate": None}}
        boxes = [(2, 3, 20, 15), (2, 21, 30, 36)]
        with patch("scripts.review_raster_rc.label_ink_boxes", return_value=boxes), patch(
            "scripts.review_raster_rc.coarse_word", side_effect=["R1", None, "39k"]
        ):
            recover_coarse_pair(image, image, image, (0, 0, 60, 40), {"kind": "R", "fields": fields})
        self.assertEqual(fields["id"]["candidate"], "R2")
        self.assertIsNone(fields["value"]["candidate"])

    def test_ocr_retry_adds_only_agreeing_unresolved_labels(self):
        box = [3, 4, 12, 10]
        image = Image.new("L", (20, 20), 255)

        def read(image, bounds, pattern, alphabet, *, rotation, scale):
            self.assertEqual(bounds, tuple(box))
            self.assertEqual(rotation, 270)
            return {"raw": "R5", "candidate": "R5"}

        reference = {"candidate": None, "readings": [{"box": box, "rotation": 270}]}
        value = {"candidate": "22k", "readings": []}
        part = {"kind": "R", "fields": {"id": reference, "value": value}}
        retry_unresolved_fields(image, [part], "rapidocr", read)
        self.assertEqual(reference["candidate"], "R5")
        self.assertEqual(value, {"candidate": "22k", "readings": []})
        self.assertEqual([item["pass"] for item in reference["readings"][1:]], ["rapidocr", "rapidocr"])

        def conflicting_read(image, bounds, pattern, alphabet, *, rotation, scale):
            candidate = "R5" if scale == 3 else "R6"
            return {"raw": candidate, "candidate": candidate}

        reference["candidate"] = None
        retry_unresolved_fields(image, [part], "rapidocr", conflicting_read)
        self.assertIsNone(reference["candidate"])

    def test_source_ocr_maps_preview_crop_before_rotation(self):
        source = Image.new("L", (10, 8), 255)
        ImageDraw.Draw(source).rectangle((1, 2, 2, 4), fill=0)
        with patch("scripts.review_raster_rc.recognize_label") as recognize:
            read_source_label(source, (2, 6, 10, 15), *field_options("R", "id"),
                              preview_size=(20, 24), rotation=90, scale=2, cutoff=None)
        crop = recognize.call_args.args[0]
        self.assertEqual(crop.size, (18, 16))
        self.assertEqual(crop.getpixel((9, 2)), 255)
        self.assertEqual(crop.getpixel((9, 13)), 0)

    def test_native_label_crosscheck_preserves_conflicting_or_weak_evidence(self):
        box = [3, 4, 12, 10]
        image = Image.new("L", (20, 20), 255)
        original = {"box": box, "candidate": "22k", "raw": "22k"}
        cases = [
            ("strong consensus", "27k", "27k", 0.85, "27k"),
            ("conflict between widths", "27k", "22k", 0.85, "22k"),
            ("weak consensus", "27k", "27k", 0.55, "22k"),
        ]
        for name, regular, wider, confidence, expected in cases:
            with self.subTest(name=name):
                evidence = {"candidate": "22k", "readings": [original]}

                def read(image, bounds, pattern, alphabet, *, rotation, scale, width_ratio):
                    value = regular if width_ratio == 1 else wider
                    return {"raw": value, "candidate": value, "score": confidence}

                with patch("scripts.review_raster_rc.read_field_with_rapidocr", side_effect=read):
                    crosscheck_native_field(image, "R", "value", evidence)
                self.assertEqual(evidence["candidate"], expected)
                self.assertEqual(evidence["readings"][0], original)
                self.assertEqual(len(evidence["readings"]), 5)

    def test_near_aligned_route_keeps_original_open_pin_gate(self):
        ink = np.zeros((20, 20), dtype=bool)
        ink[4:16, 8] = True
        pin = {"point": [9, 4], "gap_samples": 0}
        anchors = {"out": [8, 15]}
        self.assertEqual(candidate_paths(ink, pin, anchors),
                         [{"net": "out", "path": [[8, 4], [8, 15]]}])
        ink[9, 8] = False
        self.assertEqual(candidate_paths(ink, pin, anchors), [])
        ink[9, 8] = True
        self.assertEqual(candidate_paths(ink, {**pin, "gap_samples": 1}, anchors), [])

    def test_review_matches_native_high_pass_values_and_pins(self):
        netlist, vult = review(FIXTURES / "high_pass_scan.pdf", self.annotation)
        graph = parse_netlist(netlist)
        # KiCad XML from high_pass.kicad_sch, with /GND normalized to 0.
        self.assertEqual(
            {part["id"]: (part["literal"], [pin["node"] for pin in part["pins"]])
             for part in graph["components"]},
            {"c1": ("100n", ["in", "out"]), "r1": ("10k", ["out", "0"])},
        )
        self.assertEqual(vult, analyze(ROOT / "fixtures/kicad/high_pass.pdf")["source"])

    def test_open_pin_blocks_review_and_artifacts(self):
        scan = FIXTURES / "high_pass_open_scan.pdf"
        with self.assertRaisesRegex(ValueError, "different PDF"):
            review(scan, self.annotation)
        self.annotation["pdf_sha256"] = hashlib.sha256(scan.read_bytes()).hexdigest()
        with self.assertRaisesRegex(ValueError, r"R1\.2: [1-9][0-9]* preview pixels without ink"):
            review(scan, self.annotation)

    @patch("scripts.review_raster_rc.subprocess.run")
    def test_ocr_retains_ambiguous_reading_without_suggesting_a_value(self, run):
        run.return_value.stdout = b"1001"
        suggestions = suggest_fields(FIXTURES / "high_pass_scan.pdf", self.annotation)
        self.assertEqual(suggestions[0]["value"]["raw"], "1001")
        self.assertIsNone(suggestions[0]["value"]["candidate"])
        self.assertEqual(self.annotation["components"][0]["value"], "100n")

    @skipUnless(shutil.which("tesseract"), "local Tesseract is optional")
    def test_locates_fields_from_annotated_pin_positions(self):
        del self.annotation["field_boxes"]
        suggestions = suggest_fields(FIXTURES / "high_pass_scan.pdf", self.annotation)
        self.assertEqual(
            [(entry["id"]["candidate"], entry["value"]["candidate"]) for entry in suggestions],
            [("C1", "100n"), ("R1", "10k")],
        )

    def test_pin_probes_preserve_the_open_lead(self):
        intact = suggest_pins(FIXTURES / "high_pass_scan.pdf", self.annotation)
        for body, part in zip(intact, self.annotation["components"]):
            for pin, expected in zip(body["pins"], part["pins"]):
                self.assertTrue(all(abs(a - b) <= 1 for a, b in zip(pin["point"], expected["path"][0])))
                self.assertEqual(pin["gap_samples"], 0)

        scan = FIXTURES / "high_pass_open_scan.pdf"
        self.annotation["pdf_sha256"] = hashlib.sha256(scan.read_bytes()).hexdigest()
        opened = suggest_pins(scan, self.annotation)
        self.assertEqual(opened[0], intact[0])
        self.assertEqual(opened[1]["pins"][0], intact[1]["pins"][0])
        self.assertEqual(opened[1]["pins"][1], {"point": [821, 555], "gap_samples": 6})

    @skipUnless(find_spec("cv2") and shutil.which("tesseract"), "proposal tools are optional")
    def test_proposals_require_confirmation_and_preserve_open_pin(self):
        intact = FIXTURES / "high_pass_scan.pdf"
        report = propose_scan(intact, self.annotation)
        draft = report["draft_review"]
        self.assertEqual(report["status"], "needs_review")
        with self.assertRaisesRegex(ValueError, "Confirm"):
            review(intact, draft)
        draft["confirmed"] = True
        netlist, source = review(intact, draft)
        self.assertEqual(netlist, "C1 in out 100n\nR1 out 0 10k\n")
        self.assertEqual(source, analyze(ROOT / "fixtures/kicad/high_pass.pdf")["source"])

        opened = FIXTURES / "high_pass_open_scan.pdf"
        self.annotation["pdf_sha256"] = hashlib.sha256(opened.read_bytes()).hexdigest()
        report = propose_scan(opened, self.annotation)
        pin = report["components"][1]["pins"][1]
        self.assertEqual(pin["gap_samples"], 6)
        self.assertEqual(pin["candidate_paths"], [])
        self.assertNotIn("draft_review", report)

    @skipUnless(find_spec("cv2") and shutil.which("tesseract"), "proposal tools are optional")
    def test_low_pass_with_rotated_resistor_text_matches_native_rc(self):
        scan = FIXTURES / "low_pass_scan.pdf"
        self.annotation["pdf_sha256"] = hashlib.sha256(scan.read_bytes()).hexdigest()
        report = propose_scan(scan, self.annotation)
        resistor = next(part for part in report["components"] if part["kind"] == "R")
        self.assertTrue(any(reading.get("rotation") == 270 and reading["candidate"] == "10k"
                            for reading in resistor["fields"]["value"]["readings"]))
        draft = report["draft_review"]
        draft["confirmed"] = True
        netlist, source = review(scan, draft)
        # KiCad XML from rc.kicad_sch, with /GND normalized to 0.
        self.assertEqual(netlist, "C1 out 0 100n\nR1 in out 10k\n")
        self.assertEqual(source, analyze(ROOT / "fixtures/kicad/rc_mono_no_popups.pdf")["source"])

    @skipUnless(find_spec("cv2") and shutil.which("tesseract"), "proposal tools are optional")
    def test_alternate_rc_values_from_pixels(self):
        vector = ROOT / "fixtures/kicad/rc_rotated_fields.pdf"
        with TemporaryDirectory() as directory:
            scan = Path(directory) / "scan.pdf"
            with pdfplumber.open(vector) as document:
                image = document.pages[0].to_image(resolution=144, antialias=True).original
                image.convert("L").save(scan, resolution=144)
            self.annotation["pdf_sha256"] = hashlib.sha256(scan.read_bytes()).hexdigest()
            report = propose_scan(scan, self.annotation)
            parts = {part["kind"]: part for part in report["components"]}
            self.assertEqual(parts["C"]["fields"]["value"]["candidate"], "220n")
            resistor = parts["R"]["fields"]
            self.assertEqual(resistor["id"]["candidate"], "R1")
            self.assertEqual(resistor["value"]["candidate"], "22k")
            draft = report["draft_review"]
            self.assertFalse(draft["confirmed"])
            netlist, vult = review(scan, {**draft, "confirmed": True})
            self.assertEqual(netlist, "C1 out 0 220n\nR1 in out 22k\n")
            self.assertEqual(vult, analyze(vector)["source"])

    @skipUnless(find_spec("cv2") and shutil.which("tesseract"), "proposal tools are optional")
    def test_low_resolution_rotated_rc_reviews_and_keeps_the_open_wire_blocked(self):
        vector = ROOT / "fixtures/kicad/rc_rotated_fields.pdf"
        with pdfplumber.open(vector) as document:
            image = document.pages[0].to_image(resolution=144, antialias=True).original.convert("L")
        selection = {key: self.annotation[key] for key in ("symbol_region", "net_anchors")}
        reference = analyze(vector)["source"]
        with TemporaryDirectory() as directory:
            scan = Path(directory) / "scan.pdf"
            packets = {}
            for dpi in (96, 72):
                with self.subTest(dpi=dpi):
                    annotation = prepare_scan(scan, image, selection, dpi, 1, 0)
                    report = propose_scan(scan, annotation)
                    self.assertEqual(report.get("ink_mode"), "low_dpi" if dpi == 72 else None)
                    if dpi == 96:
                        self.assertFalse(report["draft_review"]["confirmed"])
                        self.assertEqual(review(scan, {**report["draft_review"], "confirmed": True}),
                                         ("C1 out 0 220n\nR1 in out 22k\n", reference))
                    parts = []
                    for part in report["components"]:
                        identifier, value = {"C": ("C1", "220n"), "R": ("R1", "22k")}[part["kind"]]
                        self.assertIn(part["fields"]["id"]["candidate"], (None, identifier))
                        self.assertIn(part["fields"]["value"]["candidate"], (None, value))
                        pins = [pin["candidate_paths"] for pin in part["pins"]]
                        self.assertEqual([len(routes) for routes in pins], [1, 1])
                        parts.append({"id": identifier, "value": value, "pins": [routes[0] for routes in pins]})
                    packet = {"components": parts, "confirmed": True, "pdf_sha256": report["pdf_sha256"]}
                    if "ink_mode" in report:
                        packet["ink_mode"] = report["ink_mode"]
                    packets[dpi] = packet
                    netlist, source = review(scan, packet)
                    self.assertEqual(netlist, "C1 out 0 220n\nR1 in out 22k\n")
                    self.assertEqual(source, reference)

            opened = image.copy()
            ImageDraw.Draw(opened).rectangle((813, 565, 828, 578), fill=255)
            for dpi, packet in packets.items():
                with self.subTest(open_wire_dpi=dpi):
                    annotation = prepare_scan(scan, opened, selection, dpi, 1, 0)
                    report = propose_scan(scan, annotation)
                    self.assertNotIn("draft_review", report)
                    self.assertNotIn("ink_mode", report)
                    with self.assertRaisesRegex(ValueError, r"C1\.2: [1-9][0-9]* preview pixels without ink"):
                        review(scan, {**packet, "pdf_sha256": annotation["pdf_sha256"]})

            def complete_labels(_pdf, _image, report):
                for part in report.get("components", ()):
                    label = {"C": ("C1", "220n"), "R": ("R1", "22k")}[part["kind"]]
                    for field, value in zip(("id", "value"), label):
                        part["fields"][field]["candidate"] = value

            with patch("scripts.review_raster_rc.crosscheck_native_labels", side_effect=complete_labels):
                annotation = prepare_scan(scan, image, selection, 72, 1, 0)
                draft = propose_scan(scan, annotation)["draft_review"]
                self.assertEqual(draft["ink_mode"], "low_dpi")
                self.assertFalse(draft["confirmed"])
                self.assertEqual(review(scan, {**draft, "confirmed": True})[1], reference)
                annotation = prepare_scan(scan, opened, selection, 72, 1, 0)
                self.assertNotIn("draft_review", propose_scan(scan, annotation))

    @skipUnless(find_spec("cv2") and shutil.which("tesseract"), "proposal tools are optional")
    def test_low_dpi_reads_offset_labels_and_preserves_review_gate(self):
        image = draw_labeled_rc((((106, 111), "R8"), ((106, 132), "68k"),
                                 ((195, 125), "C4"), ((188, 149), "47n")), font_size=20)
        selection = {"symbol_region": [49, 74, 320, 220],
                     "net_anchors": {"in": [54, 100], "out": [311, 100], "0": [255, 207]}}
        expected = "C4 out 0 47n\nR8 in out 68k\n"
        reference = analyze_netlist(expected.encode())["source"]

        opened = image.copy()
        ImageDraw.Draw(opened).rectangle((251, 184, 259, 192), fill=255)
        with TemporaryDirectory() as directory:
            scan = Path(directory) / "offset-labels.pdf"
            for dpi in (72, 96):
                with self.subTest(dpi=dpi):
                    annotation = prepare_scan(scan, image, selection, dpi, 1, 0)
                    report = propose_scan(scan, annotation)
                    draft = report["draft_review"]
                    self.assertFalse(draft["confirmed"])
                    self.assertEqual(review(scan, {**draft, "confirmed": True}), (expected, reference))

                    annotation = prepare_scan(scan, opened, selection, dpi, 1, 0)
                    self.assertNotIn("draft_review", propose_scan(scan, annotation))

    @skipUnless(find_spec("cv2") and shutil.which("tesseract"), "proposal tools are optional")
    def test_direct_source_crop_recovers_a_small_resistor_reference_at_96_dpi(self):
        image = draw_labeled_rc((((125, 61), "R3"), ((120, 77), "39k"),
                                 ((277, 131), "C6"), ((275, 147), "56n")), font_size=16)
        selection = {"symbol_region": [49, 49, 320, 220],
                     "net_anchors": {"in": [54, 100], "out": [311, 100], "0": [255, 207]}}
        expected = "C6 out 0 56n\nR3 in out 39k\n"
        reference = analyze_netlist(expected.encode())["source"]
        with TemporaryDirectory() as directory:
            scan = Path(directory) / "small-labels.pdf"
            annotation = prepare_scan(scan, image, selection, 96, 1, 0)
            draft = propose_scan(scan, annotation)["draft_review"]
            self.assertFalse(draft["confirmed"])
            self.assertEqual(review(scan, {**draft, "confirmed": True}), (expected, reference))

    @skipUnless(find_spec("cv2") and shutil.which("tesseract"), "proposal tools are optional")
    def test_ink_localization_finds_shifted_labels_and_handles_decimals(self):
        positions = ((134, 44), (122, 61), (281, 129), (281, 149))
        selection = {"symbol_region": [49, 42, 326, 220],
                     "net_anchors": {"in": [54, 100], "out": [311, 100], "0": [255, 207]}}
        cases = ((72, "125k", "47n"), (96, "12.5k", "4.7n"), (72, "12.5k", "4.7n"))

        with TemporaryDirectory() as directory:
            scan = Path(directory) / "shifted-labels.pdf"
            for dpi, resistance, capacitance in cases:
                with self.subTest(dpi=dpi, resistance=resistance):
                    labels = zip(positions, ("R7", resistance, "C3", capacitance))
                    annotation = prepare_scan(scan, draw_labeled_rc(labels, 18), selection, dpi, 1, 0)
                    report = propose_scan(scan, annotation)
                    expected = f"C3 out 0 {capacitance}\nR7 in out {resistance}\n"
                    reference = analyze_netlist(expected.encode())["source"]
                    draft = report.get("draft_review")

                    if dpi == 72 and "." in resistance and draft is None:
                        values = {part["kind"]: part["fields"]["value"]["candidate"]
                                  for part in report["components"]}
                        self.assertIn(values["R"], (resistance, None))
                        self.assertIn(values["C"], (capacitance, None))
                    else:
                        self.assertIsNotNone(draft)
                        self.assertFalse(draft["confirmed"])
                        self.assertEqual(review(scan, {**draft, "confirmed": True}), (expected, reference))

    @skipUnless(find_spec("cv2"), "OpenCV is optional")
    def test_raster_detour_trace_does_not_turn_at_an_unmarked_crossing(self):
        from scripts.raster_wire_paths import OrthogonalTrace

        ink = np.zeros((45, 45), dtype=bool)
        ink[20:22, 4:42] = True
        ink[4:42, 22:24] = True
        trace = OrthogonalTrace(ink, (0, 0, 45, 45), ())
        self.assertEqual(trace.paths([7, 20], True, {"across": [39, 20], "down": [22, 39]}),
                         {"across": [[7, 20], [39, 20]]})

    @skipUnless(find_spec("cv2"), "OpenCV is optional")
    def test_distinct_net_anchors_flag_ink_joined_outside_the_symbol(self):
        from scripts.raster_wire_paths import joined_anchors

        ink = np.zeros((45, 45), dtype=bool)
        ink[10, 2:40] = True
        ink[11:23, 20] = True
        ink[22, 20:31] = True
        ink[22:42, 30] = True
        anchors = {"in": [3, 10], "out": [39, 11], "0": [30, 40]}
        bodies = [{"kind": "R", "box": [7, 8, 14, 12]}]
        self.assertEqual(joined_anchors(ink, bodies, anchors), [["0", "out"]])
        ink[19, 20] = False
        self.assertEqual(joined_anchors(ink, bodies, anchors), [])

    @skipUnless(find_spec("cv2"), "OpenCV is optional")
    def test_crossed_raster_proposal_blocks_a_draft_even_with_complete_labels(self):
        vector = vector_fixture(scale=0.45, crossing=True, dot=True)
        selection = {"symbol_region": [45, 32, 220, 119],
                     "net_anchors": {"in": [45, 64], "out": [211, 64], "0": [171, 140]}}
        fields = [
            {"id": {"candidate": name}, "value": {"candidate": value}}
            for name, value in (("C1", "100n"), ("R1", "10k"))
        ]
        with TemporaryDirectory() as directory, pdfplumber.open(BytesIO(vector)) as document:
            scan = Path(directory) / "crossing.pdf"
            image = document.pages[0].to_image(resolution=144, antialias=True).original.convert("L")
            annotation = prepare_scan(scan, image, selection, 96, 1, 0)
            with patch("scripts.review_raster_rc.read_fields", return_value=fields):
                report = propose_scan(scan, annotation)
            self.assertEqual(report["status"], "conflicting_anchors")
            self.assertEqual(report["anchor_conflicts"], [["0", "out"]])
            self.assertNotIn("draft_review", report)
            self.assertTrue(all(len(pin["candidate_paths"]) == 1
                                for part in report["components"] for pin in part["pins"]))

    @skipUnless(find_spec("cv2") and shutil.which("tesseract"), "proposal tools are optional")
    def test_raster_rc_detour_exports_after_review_and_rejects_an_open_leg(self):
        vector = vector_fixture(scale=0.45, routed_wire="bent").replace(b"(10k)", b"(33k)")
        selection = {"symbol_region": [45, 32, 220, 119],
                     "net_anchors": {"in": [45, 64], "out": [211, 64], "0": [171, 140]}}
        with TemporaryDirectory() as directory, pdfplumber.open(BytesIO(vector)) as document:
            scan = Path(directory) / "detour.pdf"
            reference = Path(directory) / "vector.pdf"
            reference.write_bytes(vector)
            expected_export = ("C1 out 0 100n\nR1 in out 33k\n", analyze(reference)["source"])
            image = document.pages[0].to_image(resolution=144, antialias=True).original.convert("L")
            for dpi in (144, 96, 72):
                with self.subTest(dpi=dpi):
                    annotation = prepare_scan(scan, image, selection, dpi, 1, 0)
                    report = propose_scan(scan, annotation)
                    components = {part["kind"]: part for part in report["components"]}
                    connections = {}
                    for kind, expected in (("C", ["out", "0"]), ("R", ["in", "out"])):
                        routes = [pin["candidate_paths"] for pin in components[kind]["pins"]]
                        self.assertEqual([[route["net"] for route in choices] for choices in routes],
                                         [[net] for net in expected])
                        connections[kind] = [choices[0] for choices in routes]
                    self.assertGreater(len(connections["C"][0]["path"]), 4)
                    packet = {
                        "confirmed": True,
                        "pdf_sha256": annotation["pdf_sha256"],
                        "components": [
                            {"id": kind + "1", "value": value, "pins": connections[kind]}
                            for kind, value in (("C", "100n"), ("R", "33k"))
                        ],
                    }
                    self.assertEqual(review(scan, packet), expected_export)

                    opened = image.copy()
                    ImageDraw.Draw(opened).rectangle((151, 79, 159, 84), fill=255)
                    annotation = prepare_scan(scan, opened, selection, dpi, 1, 0)
                    blocked = propose_scan(scan, annotation)
                    self.assertNotIn("draft_review", blocked)
                    capacitor = next(part for part in blocked["components"] if part["kind"] == "C")
                    self.assertEqual(capacitor["pins"][0]["candidate_paths"], [])
                    with self.assertRaisesRegex(ValueError, r"C1\.1: [1-9][0-9]* preview pixels without ink"):
                        review(scan, {**packet, "pdf_sha256": annotation["pdf_sha256"]})
