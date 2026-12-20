"""Check manually traced RC wire spans on a scan and emit the reviewed netlist."""

import argparse
import csv
from functools import lru_cache, partial
import hashlib
from io import BytesIO, StringIO
import json
import logging
import math
import os
from pathlib import Path
import re
import subprocess
import sys

import numpy as np
import pdfplumber
from PIL import Image, ImageFilter, ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from circuit2dsp.converter import analyze_netlist
from circuit2vult.triage import summarize_page


def check_span(ink, start, end, name):
    """Require dark pixels at every sample along an orthogonal span."""
    x0, y0 = start
    x1, y1 = end
    if y0 == y1 and x0 != x1:
        left, right = sorted((x0, x1))
        band = ink[max(0, y0 - 1):y0 + 2, left:right + 1]
        samples = band.any(axis=0)
    elif x0 == x1 and y0 != y1:
        top, bottom = sorted((y0, y1))
        band = ink[top:bottom + 1, max(0, x0 - 1):x0 + 2]
        samples = band.any(axis=1)
    else:
        raise ValueError(f"{name}: trace each span horizontally or vertically.")
    if not samples.all():
        raise ValueError(f"{name}: {int((~samples).sum())} preview pixels without ink.")


RASTER_IMAGE_FORMATS = {".png": "PNG", ".jpg": "JPEG", ".jpeg": "JPEG", ".gif": "GIF"}


def open_scan_image(path):
    """Normalize a standalone scan for consistent preview and review coordinates."""
    try:
        with Image.open(path, formats=[RASTER_IMAGE_FORMATS[path.suffix.lower()]]) as image:
            if getattr(image, "n_frames", 1) != 1 or image.width * image.height > 20_000_000:
                raise ValueError("Upload a single image of at most 20 megapixels.")
            image.thumbnail((2400, 2400), Image.Resampling.LANCZOS)
            image = ImageOps.exif_transpose(image)
            if "A" in image.getbands() or "transparency" in image.info:
                rgba = image.convert("RGBA")
                background = Image.new("RGB", image.size, "white")
                background.paste(rgba, mask=rgba.getchannel("A"))
                return background
            return image.convert("RGB")
    except (OSError, Image.DecompressionBombError) as exc:
        raise ValueError("The image is invalid or unreadable.") from exc


def normalize_scan(image):
    """Apply the same polarity test to PDF pages and standalone scans."""
    dark, light = image.getextrema()
    if light - dark < 32:
        return image
    pixels = np.asarray(image)
    border = np.concatenate((pixels[0], pixels[-1], pixels[:, 0], pixels[:, -1]))
    if light >= 160 and np.mean(border < 96) >= .9 and np.mean(pixels < 96) >= .75:
        image = ImageOps.invert(image)
    return ImageOps.autocontrast(image) if light - dark < 192 else image


def review_image(pdf, annotation):
    reference = hashlib.sha256(pdf.read_bytes()).hexdigest()
    raster_image = pdf.suffix.lower() in RASTER_IMAGE_FORMATS
    if annotation["pdf_sha256"] != reference:
        raise ValueError("The review belongs to a different image." if raster_image
                         else "The review belongs to a different PDF.")
    if raster_image:
        return normalize_scan(open_scan_image(pdf).convert("L"))
    with pdfplumber.open(pdf) as doc:
        if len(doc.pages) != 1:
            raise ValueError("Supply a single-page raster PDF.")
        page = doc.pages[0]
        if summarize_page(page, page.extract_text())["kind"] != "raster":
            raise ValueError("Supply a single-page raster PDF.")
        if not 0 < max(page.width, page.height) <= 1200:
            raise ValueError("The scanned page exceeds the review size limit.")
        image = page.to_image(resolution=144, antialias=True).original.convert("L")
        dark, light = image.getextrema()
        image = normalize_scan(image)
        if len(page.images) == 1:
            raster = page.images[0]
            if raster["width"] == page.width and raster["height"] == page.height:
                pixels_x, pixels_y = raster["srcsize"]
                density = max(pixels_x / page.width, pixels_y / page.height)
                if density < 2:
                    strength = 200 if density < 1.15 or light - dark >= 192 else 120
                    image = image.filter(ImageFilter.UnsharpMask(radius=1, percent=strength, threshold=3))
                    image.info["source_dpi"] = 72 * density
        return image


LOW_DPI_INK_MODE = "low_dpi"
LOW_DPI_INK_CUTOFF = 215


def review_ink(image, mode=None):
    if mode is None:
        return np.asarray(image) < 190
    if mode != LOW_DPI_INK_MODE or not 60 <= image.info.get("source_dpi", 144) < 80:
        raise ValueError("Low-resolution tracing requires a matching low-resolution raster.")
    # A thin line can land between source rows. Use its gray samples without
    # closing gaps or generating pixels between adjacent source samples.
    return np.asarray(image) < LOW_DPI_INK_CUTOFF


def review(pdf, annotation):
    if "confirmed" in annotation and annotation["confirmed"] is not True:
        raise ValueError("Confirm the proposed components and paths before exporting.")
    if annotation.get("automatic") is True:
        from scripts.passive_scan import export_review
        return export_review(review_image(pdf, annotation), annotation)
    parts = annotation["components"]
    if sorted(part["id"][:1] for part in parts) != ["C", "R"]:
        raise ValueError("The review requires one resistor and one capacitor.")
    image = review_image(pdf, annotation)
    mode = annotation.get("ink_mode")
    deskew = annotation.get("deskew")
    if mode is not None and deskew is not None:
        raise ValueError("Use the original preview for low-resolution tracing.")
    if deskew is not None:
        angle, center = deskew["angle"], deskew["center"]
        if (type(angle) not in (int, float) or not 0.4 <= abs(angle) <= 2
                or not image_point(center, image.width, image.height)):
            raise ValueError("Invalid scan alignment.")
        image = align_image(image, angle, center)
    ink = review_ink(image, mode)

    anchors = {}
    terminals = set()
    lines = []
    height, width = ink.shape
    for part in parts:
        name, value, pins = part["id"], part["value"], part["pins"]
        if (not re.fullmatch(r"[RC][0-9]+", name)
                or not re.fullmatch(r"\d+(?:\.\d+)?(?:meg|[kmunp])?", value) or len(pins) != 2):
            raise ValueError("Each reviewed component needs an RC reference, value and two pins.")
        nodes = []
        for index, pin in enumerate(pins, 1):
            label, points = pin["net"], pin["path"]
            pin_name = f"{name}.{index}"
            if label not in ("in", "out", "0") or len(points) < 2:
                raise ValueError(f"{pin_name}: specify a path to an IN, OUT or ground anchor.")
            for x, y in points:
                if type(x) is not int or type(y) is not int or not (0 <= x < width and 0 <= y < height):
                    raise ValueError(f"{pin_name}: a point is outside the preview.")
            start, end = tuple(points[0]), tuple(points[-1])
            if start in terminals:
                raise ValueError(f"{pin_name}: choose a distinct component terminal.")
            terminals.add(start)
            if anchors.setdefault(label, end) != end:
                raise ValueError(f"{pin_name}: paths on the same net must share an anchor.")
            for a, b in zip(points, points[1:]):
                check_span(ink, a, b, pin_name)
            nodes.append(label)
        lines.append(" ".join((name, *nodes, value)))
    if len(anchors) != len(set(anchors.values())):
        raise ValueError("Each net must have a distinct anchor.")
    netlist = "\n".join(lines) + "\n"
    return netlist, analyze_netlist(netlist.encode())["source"]


def scaled_label_crop(image, bounds, rotation, scale, width_ratio=1):
    crop = image.crop(bounds).rotate(rotation, expand=True)
    crop = crop.resize((round(crop.width * scale * width_ratio), crop.height * scale), Image.Resampling.BICUBIC)
    return ImageOps.autocontrast(crop)


def read_field(image, bounds, pattern, alphabet, rotation=0, scale=None, psm=7):
    x0, y0, x1, y1 = bounds
    if (any(type(point) is not int for point in bounds)
            or not (0 <= x0 < x1 <= image.width and 0 <= y0 < y1 <= image.height)):
        raise ValueError("An OCR crop is outside the preview.")
    # The rotated fallback crops are tighter than the horizontal field crops.
    if scale is None:
        scale = 3 if rotation else 4
    crop = scaled_label_crop(image, bounds, rotation, scale)
    return recognize_label(crop, pattern, alphabet, psm=psm)


def recognize_label(crop, pattern, alphabet, *, psm=7):
    data = BytesIO()
    ImageOps.expand(crop, border=15, fill=255).save(data, format="PNG")
    result = subprocess.run(
        ["tesseract", "stdin", "stdout", "--psm", str(psm), "-c", f"tessedit_char_whitelist={alphabet}"],
        input=data.getvalue(),
        capture_output=True, check=True, timeout=15,
        env={"OMP_THREAD_LIMIT": "1", **os.environ},
    )
    raw = result.stdout.decode().strip()
    candidate = raw.replace("K", "k")
    return {"raw": raw, "candidate": candidate if pattern.fullmatch(candidate) else None}


def read_source_label(native, bounds, pattern, alphabet, *, preview_size, rotation, scale, cutoff):
    """Sample the label once from the scan grid, keeping the evidence box in preview coordinates."""
    left, top, right, bottom = bounds
    width, height = preview_size
    x_scale, y_scale = native.width / width, native.height / height
    crop = native.transform(
        ((right - left) * scale, (bottom - top) * scale), Image.Transform.EXTENT,
        (left * x_scale, top * y_scale, right * x_scale, bottom * y_scale),
        Image.Resampling.BICUBIC,
    )
    crop = ImageOps.autocontrast(crop.rotate(rotation, expand=True))
    if cutoff is not None:
        crop = crop.point(lambda pixel: 0 if pixel < cutoff else 255)
    return recognize_label(crop, pattern, alphabet)


def source_label_reader(preview_size, source_dpi):
    # The coarsest source lacks enough gray samples to binarize small strokes reliably.
    cutoff, scales = (None, (2, 3)) if source_dpi < 80 else (170, (4, 5))
    return partial(read_source_label, preview_size=preview_size, cutoff=cutoff), scales


def suggest_fields(pdf, annotation):
    """Read cropped fields as suggestions without changing the review."""
    return read_fields(review_image(pdf, annotation), annotation)


def read_fields(image, annotation, *, alternate_scale=False, kind=None):
    fields = {
        "id": (re.compile(r"[RC][0-9]+"), "RC0123456789"),
        "value": (re.compile(r"[0-9]+(?:\.[0-9]+)?(?:meg|[kmunp])"), "0123456789.kKmunpeg"),
    }
    if kind:
        fields["id"] = field_options(kind, "id")
    if "field_boxes" in annotation:
        return [{field: {"box": box, **read_field(image, box, *fields[field])}
                 for field, box in boxes.items()} for boxes in annotation["field_boxes"]]
    suggestions = []
    for part in annotation["components"]:
        boxes = locate_fields(image, part["pins"])
        entry = {}
        for field, options in fields.items():
            readings = [{"box": box, **read_field(image, box, *options, scale=2 if alternate_scale else None)}
                        for box in boxes]
            if alternate_scale and not any(item["candidate"] for item in readings):
                readings.extend({"box": box, **read_field(image, box, *options, scale=3, psm=8)}
                                for box in boxes)
            if field == "id" and not any(item["candidate"] for item in readings):
                # A capacitor plate can enter a label crop from its left edge.
                # Retry past a clear gutter only when the first column contains ink.
                for left, top, right, bottom in boxes:
                    columns = np.asarray(image.crop((left, top, right, bottom))).min(axis=0)
                    if columns[0] >= 190:
                        continue
                    for offset in range(1, len(columns) // 4 + 1):
                        if min(columns[offset:offset + 2]) >= 190:
                            box = [left + offset, top, right, bottom]
                            readings.append({"box": box, **read_field(image, box, *options)})
                            break
            if not any(item["candidate"] for item in readings):
                box = rotated_field_box(image, part["pins"], field)
                if box:
                    readings.extend({"box": box, "rotation": rotation,
                                     **read_field(image, box, *options, rotation=rotation,
                                                  scale=5 if alternate_scale and field == "id" else None)}
                                    for rotation in (90, 270))
            for reading in readings:
                if field == "value" and reading.get("rotation") and reading["candidate"]:
                    # A clipped rotated digit can still form a valid electrical value.
                    checks = []
                    for scale in (2, 4):
                        check = read_field(image, reading["box"], *options,
                                           rotation=reading["rotation"], scale=scale)
                        checks.append(check["raw"])
                        if check["candidate"] == reading["candidate"]:
                            break
                    else:
                        # An isolated rotated value can be segmented as a single word.
                        words = [read_field(image, reading["box"], *options, rotation=reading["rotation"],
                                            scale=size, psm=8) for size in (2, 3, 4)]
                        reading["word_readings"] = [word["raw"] for word in words]
                        choices = {word["candidate"] for word in words}
                        reading["candidate"] = choices.pop() if len(choices) == 1 else None
                    reading["scale_checks"] = checks
            candidates = {item["candidate"] for item in readings if item["candidate"] is not None}
            entry[field] = {"readings": readings,
                            "candidate": candidates.pop() if len(candidates) == 1 else None}
        suggestions.append(entry)
    return suggestions


@lru_cache(maxsize=1)
def rapidocr_reader():
    from rapidocr_onnxruntime import RapidOCR

    return RapidOCR(intra_op_num_threads=1, inter_op_num_threads=1)


def read_field_with_rapidocr(image, box, pattern, _alphabet, *, rotation, scale, width_ratio=1):
    crop = scaled_label_crop(image, box, rotation, scale, width_ratio)
    padded = ImageOps.expand(crop, border=5, fill=255).convert("RGB")
    readings, _ = rapidocr_reader()(np.asarray(padded), use_det=False, use_cls=False)
    raw, score = readings[0] if readings and len(readings) == 1 else ("", 0.0)
    value = raw.strip().replace("K", "k")
    return {"raw": raw, "score": float(score),
            "candidate": value if score >= 0.4 and pattern.fullmatch(value) else None}


def recover_low_dpi_fields(image, components, source_dpi):
    """Add corroborated label suggestions without generating a draft."""
    readers = []
    if source_dpi >= 80:
        readers.append(("tesseract_retry", read_field))
    if os.environ.get("CIRCUIT_RAPIDOCR") == "1":
        readers.append(("rapidocr", read_field_with_rapidocr))
    if not readers:
        return
    sharpened = image.filter(ImageFilter.UnsharpMask(radius=1, percent=150, threshold=0))
    for method, reader in readers:
        try:
            retry_unresolved_fields(sharpened, components, method, reader)
        except Exception:
            # A secondary engine failure must not discard the original proposal.
            logging.getLogger(__name__).warning("OCR fallback %s failed", method, exc_info=True)


def field_options(kind, field):
    if field == "id":
        return re.compile(rf"{kind}[0-9]+"), kind + "0123456789"
    return re.compile(r"[0-9]+(?:\.[0-9]+)?(?:meg|[kmunp])"), "0123456789.kKmunpeg"


def original_field_crops(evidence):
    return list(dict.fromkeys(
        (tuple(item["box"]), item.get("rotation", 0)) for item in evidence["readings"]
        if "pass" not in item
    ))[:8]


def retry_unresolved_fields(image, components, method, reader, *, scales=(3, 4), crops=None):
    for part in components:
        for field, evidence in part["fields"].items():
            if evidence["candidate"] is not None:
                continue
            options = field_options(part["kind"], field)
            candidates = set()
            for box, rotation in (original_field_crops(evidence) if crops is None else crops):
                retries = [
                    reader(image, box, *options, rotation=rotation, scale=scale)
                    for scale in scales
                ]
                evidence["readings"].extend(
                    {"box": list(box), "rotation": rotation, "pass": method, "scale": scale, **retry}
                    for scale, retry in zip(scales, retries)
                )
                if retries[0]["candidate"] and retries[0]["candidate"] == retries[1]["candidate"]:
                    candidates.add(retries[0]["candidate"])
            if len(candidates) == 1:
                evidence["candidate"] = candidates.pop()


def crosscheck_native_labels(pdf, image, report):
    """Use the scan's source grid to cross-check labels on an incomplete proposal."""
    source_dpi = image.info.get("source_dpi", 144)
    if (not 60 <= source_dpi <= 105 or "draft_review" in report or not report.get("components")
            or os.environ.get("CIRCUIT_RAPIDOCR") != "1"):
        return
    try:
        with pdfplumber.open(pdf) as document:
            raster = document.pages[0].to_image(resolution=round(source_dpi), antialias=True).original
        labels = raster.convert("L").resize(image.size, Image.Resampling.LANCZOS)
        if deskew := report.get("deskew"):
            labels = labels.rotate(deskew["angle"], Image.Resampling.BICUBIC,
                                   center=tuple(deskew["center"]), fillcolor=255)
        for part in report["components"]:
            for field, evidence in part["fields"].items():
                candidate = evidence["candidate"]
                if candidate and (source_dpi < 80 or any(
                    item.get("pass") == "rapidocr" and item["candidate"] == candidate
                    for item in evidence["readings"]
                )):
                    continue
                crosscheck_native_field(labels, part["kind"], field, evidence)
    except Exception:
        logging.getLogger(__name__).warning("Native-resolution OCR cross-check failed", exc_info=True)


def crosscheck_native_field(image, kind, field, evidence):
    options = field_options(kind, field)
    agreements = {}
    for box, rotation in original_field_crops(evidence):
        for width in (1, 1.3):
            pair = [
                read_field_with_rapidocr(image, box, *options, rotation=rotation, scale=scale, width_ratio=width)
                for scale in (3, 4)
            ]
            evidence["readings"].extend(
                {"box": list(box), "rotation": rotation, "pass": "rapidocr_native", "width_ratio": width, **item}
                for item in pair
            )
            first, second = pair
            if first["candidate"] and first["candidate"] == second["candidate"]:
                value = first["candidate"]
                agreements[value] = max(agreements.get(value, 0), min(first["score"], second["score"]))
    if len(agreements) == 1:
        value, score = next(iter(agreements.items()))
        if evidence["candidate"] is None or score >= 0.65:
            evidence["candidate"] = value


def rotated_field_box(image, pins, field):
    """Locate the stacked, quarter-turn KiCad fields above a horizontal body."""
    (x0, y0), (x1, y1) = (pin["path"][0] for pin in pins)
    if y0 != y1:
        return None
    x = (x0 + x1) // 2
    top, bottom = (-36, -22) if field == "id" else (-29, -7)
    box = (x - 10, y0 + top, x + 9, y0 + bottom)
    if 0 <= box[0] < box[2] <= image.width and 0 <= box[1] < box[3] <= image.height:
        return box
    return None


def recover_side_by_side_resistor_fields(image, resistor, fields, *, native=None):
    """Read the two vertical KiCad labels in separate crops above a horizontal resistor."""
    (x0, y0), (x1, y1) = (pin["path"][0] for pin in resistor["pins"])
    if y0 != y1 or any(reading["candidate"] is not None
                       for evidence in fields.values() for reading in evidence["readings"]):
        return

    center = (x0 + x1) // 2
    top, bottom = y0 - 46, y0 - 16
    if not (32 <= center <= image.width - 29 and 0 <= top < bottom <= image.height):
        return
    boxes = {"id": [center - 32, top, center, bottom], "value": [center, top, center + 29, bottom]}
    pairs = set()
    for rotation in (90, 270):
        pair = {}
        for field, box in boxes.items():
            if native is None:
                field_image, scales = image, (4, 5)
            elif field == "id":
                field_image, scales = image.point(lambda pixel: 0 if pixel < 200 else 255), (3, 5)
            else:
                field_image, scales = native, (3, 4)
            value = corroborate_label(field_image, box, "R", field, rotation, scales,
                                      fields[field], "native_split" if native is not None else "side_by_side")
            if value:
                pair[field] = value
        if len(pair) == len(boxes):
            pairs.add((pair["id"], pair["value"]))
    if len(pairs) == 1:
        fields["id"]["candidate"], fields["value"]["candidate"] = pairs.pop()


def corroborate_label(image, box, kind, field, rotation, scales, evidence, method):
    readings = [read_field(image, box, *field_options(kind, field), rotation=rotation, scale=scale)
                for scale in scales]
    evidence["readings"].extend(
        {"box": box, "rotation": rotation, "scale": scale, "pass": method, **reading}
        for scale, reading in zip(scales, readings))
    first, second = (reading["candidate"] for reading in readings)
    return first if first == second else None


def recover_native_rc_labels(image, native, report):
    """Recover missing labels only for an unambiguous, axis-aligned RC proposal."""
    if report.get("deskew") or "draft_review" in report:
        return
    parts = report.get("components", ())
    if [part["kind"] for part in parts] != ["C", "R"] or any(
        len(pin["candidate_paths"]) != 1 for part in parts for pin in part["pins"]
    ):
        return
    capacitor, resistor = parts
    fields = resistor["fields"]
    if any(field["candidate"] is not None for field in fields.values()):
        return
    pin_pair = {"pins": [{"path": [pin["point"]]} for pin in resistor["pins"]]}
    recover_side_by_side_resistor_fields(image, pin_pair, fields, native=native)
    if any(field["candidate"] is None for field in fields.values()):
        return

    evidence = capacitor["fields"]["id"]
    if evidence["candidate"] is None and capacitor["fields"]["value"]["candidate"] is not None:
        boxes = list(dict.fromkeys(tuple(item["box"]) for item in evidence["readings"]
                                  if not item.get("rotation")))
        agreements = {value for box in boxes
                      if (value := corroborate_label(native, list(box), "C", "id", 0, (2, 5),
                                                       evidence, "native_reference"))}
        if len(agreements) == 1:
            evidence["candidate"] = agreements.pop()
    attach_review_draft(report)


def locate_fields(image, pins):
    """Find possible field boxes near an annotated orthogonal pin pair."""
    (x0, y0), (x1, y1) = (pin["path"][0] for pin in pins)
    x, y = (x0 + x1) // 2, (y0 + y1) // 2
    if y0 == y1:
        bounds = (x - 32, y - 44, x + 29, y - 8)
    elif x0 == x1:
        bounds = (x + 9, y - 18, x + 64, y + 23)
    else:
        return []
    left, top, right, bottom = bounds
    if not (0 <= left < right <= image.width and 0 <= top < bottom <= image.height):
        return []
    return [box for _, box in read_label_words(image, bounds, scale=3)]


def read_label_words(image, bounds, *, scale):
    left, top, right, bottom = bounds
    crop = image.crop(bounds).resize(((right - left) * scale, (bottom - top) * scale),
                                    Image.Resampling.BICUBIC)
    data = BytesIO()
    crop.save(data, format="PNG")
    result = subprocess.run(
        ["tesseract", "stdin", "stdout", "--psm", "6", "tsv"],
        input=data.getvalue(), capture_output=True, check=True, timeout=15,
        env={"OMP_THREAD_LIMIT": "1", **os.environ},
    )
    words = []
    for word in csv.DictReader(StringIO(result.stdout.decode()), delimiter="\t"):
        if word["level"] != "5" or not word["text"].strip():
            continue
        dx, dy, w, h = (int(word[key]) for key in ("left", "top", "width", "height"))
        box = [max(left, left + dx // scale - 2), max(top, top + dy // scale - 2),
               min(right, left + (dx + w + scale - 1) // scale + 2),
               min(bottom, top + (dy + h + scale - 1) // scale + 2)]
        words.append((word["text"].strip(), box))
    return words


def ink_spans(occupied, gap):
    """Return half-open spans joined across short gaps within a line or word."""
    positions = np.flatnonzero(occupied)
    for span in np.split(positions, np.flatnonzero(np.diff(positions) > gap + 1) + 1):
        if span.size:
            yield int(span[0]), int(span[-1]) + 1


def label_ink_boxes(image, bounds):
    """Find compact, isolated horizontal words within a component's label region."""
    left, top, right, bottom = bounds
    if left >= right or top >= bottom:
        return []
    ink = np.asarray(image.crop(bounds)) < 166
    boxes = []
    margin = 2
    for y0, y1 in ink_spans(ink.any(axis=1), gap=1):
        height = y1 - y0
        if not 4 <= height <= 18 or y0 < margin or y1 > ink.shape[0] - margin:
            continue
        for x0, x1 in ink_spans(ink[y0:y1].any(axis=0), gap=max(3, height // 2)):
            if (max(5, height // 2) <= x1 - x0 <= 43
                    and x0 >= margin and x1 <= ink.shape[1] - margin):
                boxes.append((left + x0 - margin, top + y0 - margin,
                              left + x1 + margin, top + y1 + margin))
    return boxes


def has_decimal_ink(image, box, rotation=0, *, isolated=False):
    """Find a small baseline mark between larger strokes in a value crop."""
    import cv2

    gray = np.asarray(image.crop(box).rotate(rotation, expand=True))
    # A light decimal point can disappear at the stroke threshold.
    for cutoff in (170, 195):
        _, _, stats, _ = cv2.connectedComponentsWithStats((gray < cutoff).astype(np.uint8))
        glyphs = stats[1:]
        if len(glyphs) < 3:
            continue
        height = max(glyphs[:, cv2.CC_STAT_HEIGHT])
        limit = max(1, height // 3)
        strokes = [(x, y + h, x + w) for x, y, w, h, _ in glyphs if h >= height * 2 / 3]
        for x, y, w, h, area in glyphs:
            if 1 < area and max(w, h) <= limit:
                # At low contrast a digit can split into small baseline fragments.
                # An isolated decimal has no upper stroke directly above it.
                if isolated and (gray[:y, x:x+w] < cutoff).any():
                    continue
                neighbors = [(start, end) for start, baseline, end in strokes
                             if abs(baseline - (y + h)) <= limit]
                if any(end <= x for _, end in neighbors) and any(start >= x + w for start, _ in neighbors):
                    return True
    return False


def read_ink_label(native, box, pattern, alphabet, *, rotation, scale, reader, decimal_boxes):
    reading = reader(native, box, pattern, alphabet, rotation=rotation, scale=scale)
    candidate = reading["candidate"]
    if candidate and candidate[0].isdigit() and "." not in candidate and box in decimal_boxes:
        reading["candidate"] = None
    return reading


def recover_rotated_label_ink(image, native, region, part, reader, scales):
    left, top, _, _ = region
    transposed = image.crop(region).transpose(Image.Transpose.TRANSPOSE)
    boxes = [(left + y0, top + x0, left + y1, top + x1)
             for x0, y0, x1, y1 in label_ink_boxes(transposed, (0, 0, *transposed.size))]
    if len(boxes) != 2:
        return
    pairs = set()
    for rotation in (90, 270):
        fields = {name: {"candidate": None, "readings": []} for name in part["fields"]}
        decimal_boxes = {box for box in boxes if has_decimal_ink(image, box, rotation)}
        guarded_reader = partial(read_ink_label, reader=reader, decimal_boxes=decimal_boxes)
        retry_unresolved_fields(native, [{**part, "fields": fields}], "rotated_ink_crop", guarded_reader,
                                scales=scales, crops=[(box, rotation) for box in boxes])
        for name, field in fields.items():
            part["fields"][name]["readings"].extend(field["readings"])
        if all(field["candidate"] for field in fields.values()):
            reference, value = fields["id"], fields["value"]
            reference_boxes, value_boxes = (
                {tuple(reading["box"]) for reading in field["readings"]
                 if reading["candidate"] == field["candidate"]}
                for field in (reference, value)
            )
            if reference_boxes.isdisjoint(value_boxes):
                pairs.add((reference["candidate"], value["candidate"]))
    if len(pairs) == 1:
        pair = dict(zip(("id", "value"), next(iter(pairs))))
        if all(part["fields"][name]["candidate"] in (None, value) for name, value in pair.items()):
            for name, value in pair.items():
                part["fields"][name]["candidate"] = value


def resolve_suffix(native, size, box, rotation, options, evidence, votes):
    """Recheck a suffix tie without inferring a unit from the component type."""
    numbers = {re.match(r"[0-9.]+", token)[0] for token in votes}
    if len(votes) < 2 or len(numbers) != 1 or any(len(scales) > 1 for scales in votes.values()):
        return None
    # Require the original reading and a source-grid check on the same word.
    support = {}
    for item in evidence["readings"]:
        token = item.get("candidate")
        if token in votes and item.get("rotation", 0) == rotation and all(
                abs(a - b) <= 2 for a, b in zip(item["box"], box)):
            support.setdefault(token, set()).add(item.get("pass"))
    matches = [token for token, methods in support.items() if {None, "native_value"} <= methods]
    if len(matches) != 1:
        return None
    token = matches[0]
    for cutoff in (135, 160):
        for scale in (3, 4, 5):
            reading = read_source_label(native, box, *options, preview_size=size, rotation=rotation,
                                        scale=scale, cutoff=cutoff)
            evidence["readings"].append({"box": list(box), "rotation": rotation, "scale": scale,
                                         "pass": "suffix_check", "cutoff": cutoff, **reading})
            if reading["candidate"] != token:
                return None
    return token


def coarse_word(native, smooth, box, rotation, kind, field, evidence):
    """Require the same token at two scales and reject competing stable readings."""
    pattern, alphabet = field_options(kind, field)
    crop = ImageOps.autocontrast(smooth.crop(box).rotate(rotation, expand=True))
    sharp = crop.filter(ImageFilter.UnsharpMask(2, 150, 3))
    votes = {}
    for method, sample in (("native", None), ("sharp", sharp), ("smooth", crop)):
        if method == "smooth" and field == "value":
            # Smoothing can erase the decimal point in a small value.
            continue
        for scale in (3, 4, 5):
            if sample is None:
                reading = read_source_label(native, box, pattern, alphabet, preview_size=smooth.size,
                                            rotation=rotation, scale=scale, cutoff=None)
            else:
                enlarged = sample.resize((sample.width * scale, sample.height * scale), Image.Resampling.LANCZOS)
                reading = recognize_label(enlarged, pattern, alphabet)
            evidence["readings"].append({"box": list(box), "rotation": rotation, "scale": scale,
                                         "pass": f"coarse_{method}", **reading})
            if token := reading["candidate"]:
                votes.setdefault(token, set()).add(scale)
    # A leading zero before another digit can be a lost decimal point.
    # Never insert a point or infer the unit from the component type.
    stable = [token for token, scales in votes.items()
              if len(scales) >= 2 and not re.match(r"0[0-9]", token)]
    token = stable[0] if len(stable) == 1 else None
    if field == "value" and not stable:
        token = resolve_suffix(native, smooth.size, box, rotation, (pattern, alphabet), evidence, votes)
    if not token or re.match(r"0[0-9]", token):
        return None
    if field == "value" and "." not in token:
        if has_decimal_ink(smooth, box, rotation, isolated=True) or any("." in t for t in votes):
            return None
    return token


def recover_coarse_pair(preview, smooth, native, region, part):
    """Locate two isolated words on the preview before resampling the source."""
    left, top, _, _ = region
    boxes = label_ink_boxes(preview, region)
    orientations = (0,)
    if len(boxes) != 2 and horizontal_pin_pair(part):
        transposed = preview.crop(region).transpose(Image.Transpose.TRANSPOSE)
        boxes = [(left + y0, top + x0, left + y1, top + x1)
                 for x0, y0, x1, y1 in label_ink_boxes(transposed, (0, 0, *transposed.size))]
        orientations = (90, 270)
    if len(boxes) != 2:
        return
    fields = part["fields"]
    pairs = set()
    for rotation in orientations:
        ids = [coarse_word(native, smooth, box, rotation, part["kind"], "id", fields["id"])
               for box in boxes]
        if sum(bool(item) for item in ids) != 1:
            continue
        reference = ids[0] or ids[1]
        value_box = boxes[ids.index(None)]
        value = coarse_word(native, smooth, value_box, rotation, part["kind"], "value", fields["value"])
        if value:
            pairs.add((reference, value))
    if len(pairs) == 1:
        pair = dict(zip(("id", "value"), pairs.pop()))
        if all(fields[name]["candidate"] in (None, value) for name, value in pair.items()):
            for name, value in pair.items():
                fields[name]["candidate"] = value


def recover_label_ink(image, native, parts, reader, scales, source_dpi, preview):
    """Try ink-based crops after OCR segmentation leaves fields unresolved."""
    for part in parts:
        if all(field["candidate"] for field in part["fields"].values()):
            continue
        left, top, right, bottom = part["box"]
        x, y = (left + right) // 2, (top + bottom) // 2
        horizontal = horizontal_pin_pair(part)
        if horizontal:
            bounds = (x - 52, top - 53, x + 52, top - 1)
        else:
            bounds = (right + 1, y - 29, right + 62, y + 35)
        left, top, right, bottom = bounds
        region = (max(left, 0), max(top, 0), min(right, image.width), min(bottom, image.height))
        if region[0] >= region[2] or region[1] >= region[3]:
            continue
        boxes = label_ink_boxes(image, region)[:8]
        decimal_boxes = {box for box in boxes if has_decimal_ink(image, box)}
        value = part["fields"]["value"]
        if decimal_boxes and value["candidate"] and "." not in value["candidate"]:
            value["candidate"] = None
        guarded_reader = partial(read_ink_label, reader=reader, decimal_boxes=decimal_boxes)
        retry_unresolved_fields(native, [part], "ink_crop", guarded_reader, scales=scales,
                                crops=[(box, 0) for box in boxes])
        if all(field["candidate"] for field in part["fields"].values()):
            continue
        if source_dpi < 80:
            recover_coarse_pair(preview, image, native, region, part)
        elif horizontal:
            recover_rotated_label_ink(image, native, region, part, reader, scales)


def recover_offset_labels(image, native, report):
    """Read a reference and value together from the opposite side of a symbol."""
    if report.get("deskew") or "draft_review" in report:
        return
    parts = report.get("components", ())
    if any(len(pin["candidate_paths"]) != 1 for part in parts for pin in part["pins"]):
        return
    for part in parts:
        fields = part["fields"]
        if all(field["candidate"] for field in fields.values()):
            continue
        left, top, right, bottom = part["box"]
        x, y = (left + right) // 2, (top + bottom) // 2
        if horizontal_pin_pair(part):
            bounds = (x - 39, bottom + 2, x + 40, bottom + 52)
        else:
            bounds = (left - 61, y - 27, left - 2, y + 27)
        left, top, right, bottom = bounds
        bounds = (max(left, 0), max(top, 0), min(right, image.width), min(bottom, image.height))
        left, top, right, bottom = bounds
        if left >= right or top >= bottom:
            continue

        pairs = []
        for source, scale in ((image, 3), (native, 4)):
            words = read_label_words(source, bounds, scale=scale)
            pair = {}
            for field, evidence in fields.items():
                pattern, _ = field_options(part["kind"], field)
                matching = []
                for raw, box in words:
                    value = raw.replace("K", "k")
                    x0, y0, x1, y1 = box
                    # A word touching the crop can be missing digits or its unit suffix.
                    if left < x0 < x1 < right and top < y0 < y1 < bottom and pattern.fullmatch(value):
                        matching.append(value)
                        evidence["readings"].append({"raw": raw, "box": box, "candidate": value,
                                                     "scale": scale, "pass": "offset_pair"})
                if len(matching) == 1:
                    pair[field] = matching[0]
            pairs.append(pair if len(words) == 2 and len(pair) == 2 else {})
        first, second = pairs
        if first and first == second and all(fields[key]["candidate"] in (None, value)
                                             for key, value in first.items()):
            for field, value in first.items():
                fields[field]["candidate"] = value


def crosscheck_unconfirmed_values(native, report):
    """Check lone value readings from partial proposals on the source grid."""
    if report.get("deskew") or "draft_review" in report:
        return
    for part in report["components"]:
        evidence = part["fields"]["value"]
        candidate = evidence["candidate"]
        if candidate is None:
            continue
        supporting = [item for item in evidence["readings"] if item["candidate"] == candidate]
        if len(supporting) != 1 or candidate in supporting[0].get("scale_checks", []):
            continue
        original = supporting[0]
        checked = corroborate_label(native, original["box"], part["kind"], "value",
                                    original.get("rotation", 0), (3, 5), evidence, "native_value")
        if checked != candidate:
            evidence["candidate"] = None


def suggest_pins(pdf, annotation):
    """Propose pin positions for the standard-size KiCad RC symbols."""
    return probe_pins(np.asarray(review_image(pdf, annotation)) < 190, annotation["symbol_boxes"])


def is_standard_rc_body(width, height):
    return max(width, height) >= 1.4 * min(width, height) and max(width, height) <= 40


def horizontal_pin_pair(part):
    left, top, right, bottom = part["box"]
    return (right - left > bottom - top) == (part["kind"] in ("R","L"))


def probe_pins(ink, bodies):
    height, width = ink.shape
    suggestions = []
    for body in bodies:
        kind, box = body["kind"], body["box"]
        left, top, right, bottom = box
        if (kind not in ("R", "C") or any(type(point) is not int for point in box)
                or not (0 <= left < right < width and 0 <= top < bottom < height)):
            raise ValueError("Specify an R or C body within the preview.")
        w, h = right - left, bottom - top
        if not is_standard_rc_body(w, h):
            raise ValueError("Expected an orthogonal, standard-size KiCad RC body.")
        horizontal = horizontal_pin_pair(body)
        x, y = (left + right) // 2, (top + bottom) // 2
        center, cross = (x, y) if horizontal else (y, x)
        extent = width if horizontal else height
        # The fixture symbols have a 3.81 mm centre-to-pin pitch at 144 DPI.
        pins = []
        for direction, edge in zip((-1, 1), (left, right) if horizontal else (top, bottom)):
            pin = center + direction * 22
            end = pin + direction * 8
            if not 0 <= end < extent:
                raise ValueError("A pin probe extends beyond the preview.")
            start, stop = sorted((edge, end))
            band = ink if horizontal else ink.T
            samples = band[max(0, cross - 1):cross + 2, start:stop + 1].any(axis=0)
            pins.append({"point": [pin, cross] if horizontal else [cross, pin],
                         "gap_samples": int((~samples).sum())})
        suggestions.append({"kind": kind, "box": box, "pins": pins})
    return suggestions


def image_point(point, width, height):
    x, y = point
    return type(x) is int and type(y) is int and 0 <= x < width and 0 <= y < height


def candidate_paths(ink, pin, anchors):
    """Evaluate straight and single-bend routes to reviewer-supplied anchors."""
    if pin["gap_samples"]:
        return []
    start = pin["point"]
    paths = []
    for net, end in anchors.items():
        if start == end:
            continue
        bends = ([None] if start[0] == end[0] or start[1] == end[1]
                 else [[start[0], end[1]], [end[0], start[1]]])
        for bend in bends:
            path = [start, bend, end] if bend else [start, end]
            try:
                for a, b in zip(path, path[1:]):
                    check_span(ink, a, b, net)
            except ValueError:
                continue
            paths.append({"net": net, "path": path})
    # A one-pixel transverse offset can make two equivalent bends or leave
    # an uninked one-pixel stub. Test a straight trace on the anchor's axis.
    for net, end in anchors.items():
        dx, dy = abs(end[0] - start[0]), abs(end[1] - start[1])
        if min(dx, dy) != 1 or max(dx, dy) < 4:
            continue
        shifted = [end[0], start[1]] if dx < dy else [start[0], end[1]]
        try:
            check_span(ink, shifted, end, net)
        except ValueError:
            continue
        paths = [route for route in paths if route["net"] != net]
        paths.append({"net": net, "path": [shifted, end]})
    return paths


def trace_unresolved_pins(ink, region, components, anchors):
    from scripts.raster_wire_paths import OrthogonalTrace

    unresolved = [(part, index, pin) for part in components for index, pin in enumerate(part["pins"])
                  if not pin["candidate_paths"]]
    if not unresolved:
        return
    x0, y0, x1, y1 = region
    points = [*anchors.values(), *(pin["point"] for _, _, pin in unresolved)]
    bounds = (max(0, min(x0, *(p[0] for p in points)) - 4),
              max(0, min(y0, *(p[1] for p in points)) - 4),
              min(ink.shape[1], max(x1, *(p[0] for p in points)) + 5),
              min(ink.shape[0], max(y1, *(p[1] for p in points)) + 5))
    if max(bounds[2] - bounds[0], bounds[3] - bounds[1]) > 620:
        return
    tracer = OrthogonalTrace(ink, bounds, components)
    for part, index, pin in unresolved:
        left, top, right, bottom = part["box"]
        other_pin = part["pins"][1 - index]
        horizontal = abs(pin["point"][0] - other_pin["point"][0]) > abs(pin["point"][1] - other_pin["point"][1])
        # Use a shorter terminal lead when an observed corner lies before the nominal pin.
        edge = ([left, right] if horizontal else [top, bottom])[index]
        direction = (-1, 1)[index]
        start = pin["point"].copy()
        along = 0 if horizontal else 1
        start[along] = edge + direction * 3
        terminal = start.copy()
        terminal[along] = edge
        if not image_point(start, ink.shape[1], ink.shape[0]):
            continue
        try:
            check_span(ink, terminal, start, "lead")
        except ValueError:
            continue
        routes = []
        for net, path in tracer.paths(start, horizontal, anchors).items():
            try:
                for first, last in zip(path, path[1:]):
                    check_span(ink, first, last, net)
            except ValueError:
                continue
            routes.append({"net": net, "path": [terminal, *path]})
        if routes:
            pin.update(point=terminal, gap_samples=0, candidate_paths=routes)


def recover_clipped_suffix(image, parts):
    """A cropped unit can look like a digit. Widen the box and recheck the decimal."""
    for part in parts:
        field = part["fields"]["value"]
        if field["candidate"] or any(r.get("candidate") for r in field["readings"]):
            continue
        # Require a decimal reading and an unfinished glyph touching the crop edge.
        candidates = set()
        tried = set()
        for reading in list(field["readings"]):
            if reading.get("rotation") or not re.fullmatch(r"\d+\.\d+", reading.get("raw", "")):
                continue
            x, y, u, v = reading["box"]
            if (x, y, u, v) in tried or len(tried) >= 2 or min(x,y)<2 or v+4>image.height:
                continue
            tried.add((x,y,u,v))
            if image.crop((u-1,y,u,v)).getextrema()[0] >= 190:
                continue
            box = [x-2, y-2, min(image.width, u+12), v+4]
            choices = set()
            for scale in (4, 6):
                check = read_field(image, box, *field_options(part["kind"], "value"), scale=scale)
                field["readings"].append({"box": box, "pass": "expanded_suffix", "scale": scale, **check})
                choices.add(check["candidate"])
            if len(choices) != 1 or not (token := choices.pop()):
                continue
            match = re.fullmatch(r"(\d+\.\d+)(?:meg|[kmunp])", token)
            if not match:
                continue
            # The crop can lose the whole suffix or leave a stroke that
            # reads as one digit. Never change the observed decimal place.
            number = match[1]
            raw = reading["raw"]
            if raw[:-1] == number:
                candidates.add(token)
            elif raw == number and u < box[2] and has_decimal_ink(image, box, isolated=True):
                # An inferred suffix also needs new ink beyond the old edge.
                extension = np.asarray(image.crop((u, y, box[2], v)))
                if (extension < 190).any(axis=0).sum() >= 2:
                    candidates.add(token)
        if len(candidates) == 1:
            field["candidate"] = candidates.pop()


def propose_scan(pdf, annotation):
    """Build an evidence report from a selected region and named wire anchors."""
    image = review_image(pdf, annotation)
    if annotation.get("automatic") is True:
        from scripts.passive_scan import propose
        return propose(image, annotation["pdf_sha256"])
    left, top, right, bottom = annotation["symbol_region"]
    if not (image_point((left, top), image.width, image.height)
            and image_point((right - 1, bottom - 1), image.width, image.height)
            and 0 < right - left <= 600 and 0 < bottom - top <= 600):
        raise ValueError("Choose a symbol search region of at most 600 by 600 preview pixels.")
    anchors = annotation["net_anchors"]
    if (set(anchors) != {"in", "out", "0"}
            or any(not image_point(point, image.width, image.height) for point in anchors.values())
            or len({tuple(point) for point in anchors.values()}) != 3):
        raise ValueError("Choose distinct IN, OUT and ground anchors within the preview.")
    metadata = {"pdf_sha256": annotation["pdf_sha256"], "image_size": list(image.size)}
    region = (left, top, right, bottom)
    report = propose_with_alignment(image, region, anchors, metadata)
    if report.get("anchor_conflicts"):
        return report
    source_dpi = image.info.get("source_dpi", 144)
    native = None
    offset_image = image
    if 60 <= source_dpi < 80 and "draft_review" not in report:
        def routed_pins(proposal):
            return sum(len(pin["candidate_paths"]) == 1 for part in proposal.get("components", [])
                       for pin in part["pins"])

        if routed_pins(report) < 4:
            with pdfplumber.open(pdf) as doc:
                native = doc.pages[0].to_image(resolution=round(source_dpi), antialias=False).original
            geometry = native.convert("L").resize(image.size, Image.Resampling.NEAREST)
            retry = propose_aligned(image, region, anchors, {**metadata, "ink_mode": LOW_DPI_INK_MODE},
                                    symbol_image=geometry)
            if retry.get("anchor_conflicts"):
                return retry
            if routed_pins(retry) == 4:
                report = retry
    if 60 <= source_dpi <= 105 and "draft_review" not in report and report.get("components"):
        if native is None:
            with pdfplumber.open(pdf) as doc:
                native = doc.pages[0].to_image(resolution=round(source_dpi), antialias=False).original
        native = native.convert("L")
        source_grid = native.resize(image.size, Image.Resampling.NEAREST)
        crosscheck_unconfirmed_values(source_grid, report)
        if source_dpi >= 80:
            recover_native_rc_labels(image, source_grid, report)
        offset_image = native.resize(image.size, Image.Resampling.LANCZOS)
    crosscheck_native_labels(pdf, image, report)
    recover_offset_labels(image, offset_image, report)
    if (native is not None and "draft_review" not in report and not report.get("deskew")
            and (parts := report.get("components")) and all(
                len(pin["candidate_paths"]) == 1 for part in parts for pin in part["pins"]
            )):
        reader, scales = source_label_reader(image.size, source_dpi)
        try:
            retry_unresolved_fields(native, parts, "source_crop", reader, scales=scales)
            recover_label_ink(offset_image, native, parts, reader, scales, source_dpi, image)
        except subprocess.SubprocessError:
            logging.getLogger(__name__).warning("Source-grid OCR failed", exc_info=True)
    if native is not None and "draft_review" not in report:
        aligned = align_image(image, **report["deskew"]) if report.get("deskew") else image
        recover_clipped_suffix(aligned, report.get("components", []))
    if ("draft_review" not in report and not report.get("deskew")
            and (parts := report.get("components")) and all(
                len(pin["candidate_paths"]) == 1 for part in parts for pin in part["pins"])):
        from circuit2dsp.small_print import tiny_pairs
        tiny_pairs(image, parts)
        if native is not None and 90 <= source_dpi <= 105 and draft_components(parts) is None:
            tiny_pairs(image, parts, native=native)
    # The last OCR pass can complete the labels after the routes were selected.
    attach_review_draft(report)
    return report


def propose_with_alignment(image, region, anchors, metadata):
    left, top, right, bottom = region
    original = propose_aligned(image, region, anchors, metadata)
    if "draft_review" in original or original.get("anchor_conflicts"):
        return original

    angle = scan_angle(image.crop((left, top, right, bottom)))
    if angle is None:
        return original
    center = [(left + right) // 2, (top + bottom) // 2]
    theta = math.radians(angle)
    cos, sin = math.cos(theta), math.sin(theta)
    translated = {}
    for name, (x, y) in anchors.items():
        dx, dy = x - center[0], y - center[1]
        translated[name] = [round(center[0] + cos * dx + sin * dy),
                            round(center[1] - sin * dx + cos * dy)]
    if not all(image_point(point, image.width, image.height) for point in translated.values()):
        return original

    aligned = propose_aligned(align_image(image, angle, center), region,
                              translated, {**metadata, "deskew": {"angle": angle, "center": center}},
                              ocr_image=image.rotate(angle, Image.Resampling.BICUBIC,
                                                     center=center, fillcolor=255))
    def unique_routes(report):
        return sum(len(pin["candidate_paths"]) == 1 for part in report.get("components", [])
                   for pin in part["pins"])
    return aligned if unique_routes(aligned) > unique_routes(original) else original


def align_image(image, angle, center):
    # Nearest-neighbor rotation keeps the wire evidence tied to sampled ink.
    return image.rotate(angle, Image.Resampling.NEAREST, center=center, fillcolor=255)


def scan_angle(region):
    """Find the small rotation that best concentrates ink in rows and columns."""
    def score(image):
        ink = np.asarray(image) < 190
        return sum(int(counts @ counts) for counts in (ink.sum(axis=0), ink.sum(axis=1)))

    baseline = score(region)
    angles = [step / 8 for step in range(-16, 17) if abs(step) >= 4]
    best = max(angles, key=lambda angle: score(
        region.rotate(angle, Image.Resampling.BILINEAR, fillcolor=255)))
    improved = score(region.rotate(best, Image.Resampling.BILINEAR, fillcolor=255))
    return best if improved > 1.02 * baseline else None


def propose_aligned(image, region, anchors, metadata, *, ocr_image=None, symbol_image=None):
    from scripts.raster_rc_geometry import locate_symbols
    from scripts.raster_wire_paths import joined_anchors

    left, top, right, bottom = region
    symbols = (symbol_image if symbol_image is not None else image).crop(region)
    bodies = [{"kind": kind, "box": [left + x, top + y, left + x + w, top + y + h]}
              for kind, (x, y, w, h) in locate_symbols(np.asarray(symbols), 144)
              if is_standard_rc_body(w, h)]
    if sorted(body["kind"] for body in bodies) != ["C", "R"]:
        return {**metadata, "status": "unresolved_symbols", "symbols": bodies}
    ink = review_ink(image, metadata.get("ink_mode"))
    components = probe_pins(ink, bodies)
    field_annotation = {"components": [
        {"pins": [{"path": [pin["point"]]} for pin in part["pins"]]} for part in components
    ]}
    text_image = ocr_image if ocr_image is not None else image
    fields = read_fields(text_image, field_annotation)
    for part, readings in zip(components, fields):
        part["fields"] = readings
        for pin in part["pins"]:
            routes = candidate_paths(ink, pin, anchors)
            pin["candidate_paths"] = routes
            if len(routes) == 1:
                pin["point"] = routes[0]["path"][0]
    trace_unresolved_pins(ink, region, components, anchors)
    report = {**metadata, "status": "needs_review", "components": components}
    if all(len(pin["candidate_paths"]) == 1 for part in components for pin in part["pins"]):
        conflicts = joined_anchors(ink, bodies, anchors)
        if conflicts:
            return {**report, "status": "conflicting_anchors", "anchor_conflicts": conflicts}
    draft = draft_components(components)
    if (draft is None and all(len(pin["candidate_paths"]) == 1 for part in components for pin in part["pins"])):
        # Retry incomplete text only when the geometry supports a unique route at every pin.
        alternate = read_fields(text_image, field_annotation, alternate_scale=True)
        candidates = [{**part, "fields": fields} for part, fields in zip(components, alternate)]
        draft = draft_components(candidates)
        if draft is not None:
            report["components"] = candidates
        elif image.info.get("source_dpi", 144) >= 120:
            # Keep the two established OCR passes before trying the different label layout.
            for part, retry, annotation in zip(components, candidates, field_annotation["components"]):
                if part["kind"] != "R":
                    continue
                fields = part["fields"]
                if all(field["candidate"] is None for field in fields.values()):
                    for name, evidence in fields.items():
                        evidence["readings"].extend(retry["fields"][name]["readings"])
                    recover_side_by_side_resistor_fields(text_image, annotation, fields)
            if (os.environ.get("CIRCUIT_RAPIDOCR") == "1"
                    and any(len(pin["candidate_paths"][0]["path"]) > 3
                            for part in components for pin in part["pins"])
                    and draft_components(components) is None):
                reader = partial(read_field_with_rapidocr, width_ratio=1.25)
                try:
                    retry_unresolved_fields(text_image, components, "rapidocr_detour", reader)
                except Exception:
                    logging.getLogger(__name__).warning("Detour OCR fallback failed", exc_info=True)
            draft = draft_components(components)
    if draft is not None:
        report["draft_review"] = {**metadata, "confirmed": False, "components": draft}
    elif 60 <= (source_dpi := image.info.get("source_dpi", 144)) <= 105:
        recover_low_dpi_fields(text_image, components, source_dpi)
    return report


def attach_review_draft(report):
    components = report.get("components")
    if not components or "draft_review" in report:
        return
    draft = draft_components(components)
    if draft is not None:
        packet = {key: report[key] for key in ("pdf_sha256", "image_size", "deskew", "ink_mode")
                  if key in report}
        report["draft_review"] = {**packet, "confirmed": False, "components": draft}


def draft_components(components):
    """Build a draft only when every field and route has one candidate."""
    draft = []
    for part in components:
        name = part["fields"]["id"]["candidate"]
        value = part["fields"]["value"]["candidate"]
        paths = [pin["candidate_paths"] for pin in part["pins"]]
        if not name or not name.startswith(part["kind"]) or not value or any(len(route) != 1 for route in paths):
            return None
        draft.append({"id": name, "value": value, "pins": [route[0] for route in paths]})
    return draft


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("review", type=Path)
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--suggest-fields", action="store_true", help="Print local OCR suggestions for selected boxes.")
    output.add_argument("--suggest-pins", action="store_true", help="Probe pin locations near selected symbol bodies.")
    output.add_argument("--propose-scan", action="store_true", help="Propose symbols, fields and wire routes for review.")
    output.add_argument("--vult", action="store_true", help="Print Vult instead of a netlist.")
    args = parser.parse_args()
    try:
        annotation = json.loads(args.review.read_text())
        if args.suggest_fields:
            print(json.dumps(suggest_fields(args.pdf, annotation), indent=2))
            return
        if args.suggest_pins:
            print(json.dumps(suggest_pins(args.pdf, annotation), indent=2))
            return
        if args.propose_scan:
            print(json.dumps(propose_scan(args.pdf, annotation), indent=2))
            return
        netlist, vult = review(args.pdf, annotation)
    except (ImportError, KeyError, OSError, TypeError, ValueError, subprocess.SubprocessError) as exc:
        parser.exit(1, f"Review blocked: {exc}\n")
    print(vult if args.vult else netlist, end="")


if __name__ == "__main__":
    main()
