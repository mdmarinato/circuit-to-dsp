"""Read optional OCR value candidates beside located raster RC symbols."""

import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

import pdfplumber

import cv2
import numpy as np

from raster_rc_geometry import locate_symbols

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from circuit2dsp.vector_rc import rc_label_words, read_rc_label

VALUE = re.compile(r"(?:\d+(?:\.\d+)?|\.\d+)[kmunp]")


def read_line(image, bounds, dpi, rotation=0, mode=7):
    left, top, right, bottom = bounds
    crop = image[max(0, top):bottom, max(0, left):right]
    if not crop.size:
        return ""
    if rotation:
        crop = np.rot90(crop, rotation)
    if dpi < 300:
        scale = 300 / dpi
        crop = cv2.resize(crop, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    crop = np.pad(crop, 15, constant_values=255)
    encoded, data = cv2.imencode(".png", crop)
    if not encoded:
        raise ValueError("Could not encode the OCR crop.")
    result = subprocess.run(
        ["tesseract", "stdin", "stdout", "--psm", str(mode), "-c",
         "tessedit_char_whitelist=0123456789.kKmunpRC"],
        input=data.tobytes(), capture_output=True, check=True, timeout=15,
    )
    return result.stdout.decode().strip()


def value_candidates(image, dpi):
    """Return OCR evidence, retaining unresolved and conflicting readings."""
    unit = dpi / 72
    for kind, (x, y, width, height) in locate_symbols(image, dpi):
        right = x + width
        middle_y = y + height / 2
        # Typical KiCad field placements beside the body or just above it.
        crops = [
            (right - unit, middle_y - unit, right + 15 * unit, middle_y + 5 * unit),
            (x - 5 * unit, y - 5.5 * unit, right + 8 * unit, y + 0.25 * unit),
        ]
        readings = []
        for crop in crops:
            bounds = [round(point) for point in crop]
            text = read_line(image, bounds, dpi)
            readings.append({"box_xyxy": bounds, "text": text})
        suffixes = "k" if kind == "R" else "munp"

        def plausible_values():
            return {token for row in readings for token in row["text"].replace("K", "k").split()
                    if VALUE.fullmatch(token) and token[-1] in suffixes}

        plausible = plausible_values()
        if not plausible and dpi >= 144:
            # Rotated fields can extend farther above the body. Parse whole
            # OCR tokens so overlapping designators cannot become values.
            above = [round(point) for point in
                     (x, y - 21 * unit, right, y - 0.5 * unit)]
            for rotation in (1, 3):
                text = read_line(image, above, dpi, rotation=rotation, mode=11)
                readings.append({"box_xyxy": above, "rotation_degrees_ccw": rotation * 90,
                                 "text": text})
            plausible = plausible_values()
        yield {"kind": kind, "body_xywh": [x, y, width, height], "readings": readings,
               "value_candidate": next(iter(plausible)) if len(plausible) == 1 else None}


def add_pdf_evidence(components, source, crop, dpi):
    """Use selectable fields as independent evidence for detected bodies."""
    resistors = [item for item in components if item["kind"] == "R"]
    if len(resistors) != 1:
        return
    points_per_pixel = 72 / dpi
    scale = min(resistors[0]["body_xywh"][2:]) * points_per_pixel / 12
    with pdfplumber.open(source) as document:
        words = rc_label_words(document.pages[0].crop(crop), scale)
    for item in components:
        x, y, width, height = item["body_xywh"]
        center = (crop[0] + (x + width / 2) * points_per_pixel,
                  crop[1] + (y + height / 2) * points_per_pixel)
        try:
            reference, value, _, word = read_rc_label(words, item["kind"], center, scale)
        except ValueError as error:
            item["pdf_evidence_error"] = str(error)
            continue
        item["pdf_evidence"] = {
            "reference": reference, "literal": value,
            "box_pdf_points": [word[key] for key in ("x0", "top", "x1", "bottom")],
        }
        ocr = item["value_candidate"]
        if ocr is not None and ocr != value:
            item["combined_status"] = "conflict"
            item["combined_value"] = None
        else:
            item["combined_status"] = "agreement" if ocr else "pdf_text"
            item["combined_value"] = value


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("benchmark", type=Path)
    parser.add_argument("--pdf-text", action="store_true",
                        help="Include selectable text from the original fixture PDFs.")
    args = parser.parse_args()
    manifest = json.loads((args.benchmark / "manifest.json").read_text())
    for row in manifest:
        image = cv2.imread(str(args.benchmark / row["image"]), cv2.IMREAD_GRAYSCALE)
        if image is None:
            raise ValueError(f"Could not read {row['image']}")
        components = list(value_candidates(image, row["dpi"]))
        if args.pdf_text and row["crop_pdf_points"]:
            add_pdf_evidence(components, ROOT / row["source"], row["crop_pdf_points"], row["dpi"])
        print(json.dumps({"image": row["image"], "dpi": row["dpi"], "components": components}))
