"""Check manually traced RC wire spans on a scan and emit the reviewed netlist."""

import argparse
import csv
from functools import lru_cache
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
from converter import analyze_netlist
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


RASTER_IMAGE_FORMATS = {".png": "PNG", ".jpg": "JPEG", ".gif": "GIF"}


def open_scan_image(path):
    """Normalize a standalone scan for consistent preview and review coordinates."""
    try:
        with Image.open(path, formats=[RASTER_IMAGE_FORMATS[path.suffix]]) as image:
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


def review_image(pdf, annotation):
    reference = hashlib.sha256(pdf.read_bytes()).hexdigest()
    raster_image = pdf.suffix in RASTER_IMAGE_FORMATS
    if annotation["pdf_sha256"] != reference:
        raise ValueError("The review belongs to a different image." if raster_image
                         else "The review belongs to a different PDF.")
    if raster_image:
        return open_scan_image(pdf).convert("L")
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
        # Restore pale linework while leaving near-uniform backgrounds alone.
        if 32 <= light - dark < 192:
            image = ImageOps.autocontrast(image)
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


def review(pdf, annotation):
    if "confirmed" in annotation and annotation["confirmed"] is not True:
        raise ValueError("Confirm the proposed components and paths before exporting.")
    parts = annotation["components"]
    if sorted(part["id"][:1] for part in parts) != ["C", "R"]:
        raise ValueError("The review requires one resistor and one capacitor.")
    image = review_image(pdf, annotation)
    deskew = annotation.get("deskew")
    if deskew is not None:
        angle, center = deskew["angle"], deskew["center"]
        if (type(angle) not in (int, float) or not 0.4 <= abs(angle) <= 2
                or not image_point(center, image.width, image.height)):
            raise ValueError("Invalid scan alignment.")
        image = align_image(image, angle, center)
    ink = np.asarray(image) < 190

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


def suggest_fields(pdf, annotation):
    """Read cropped fields as suggestions without changing the review."""
    return read_fields(review_image(pdf, annotation), annotation)


def read_fields(image, annotation, *, alternate_scale=False):
    fields = {
        "id": (re.compile(r"[RC][0-9]+"), "RC0123456789"),
        "value": (re.compile(r"[0-9]+(?:\.[0-9]+)?(?:meg|[kmunp])"), "0123456789.kKmunpeg"),
    }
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


def retry_unresolved_fields(image, components, method, reader):
    for part in components:
        for field, evidence in part["fields"].items():
            if evidence["candidate"] is not None:
                continue
            options = field_options(part["kind"], field)
            candidates = set()
            for box, rotation in original_field_crops(evidence):
                retries = [
                    reader(image, box, *options, rotation=rotation, scale=scale)
                    for scale in (3, 4)
                ]
                evidence["readings"].extend(
                    {"box": list(box), "rotation": rotation, "pass": method, **retry}
                    for retry in retries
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
    crop = image.crop(bounds).resize(((right - left) * 3, (bottom - top) * 3), Image.Resampling.BICUBIC)
    data = BytesIO()
    crop.save(data, format="PNG")
    result = subprocess.run(
        ["tesseract", "stdin", "stdout", "--psm", "6", "tsv"],
        input=data.getvalue(), capture_output=True, check=True, timeout=15,
        env={"OMP_THREAD_LIMIT": "1", **os.environ},
    )
    boxes = []
    for word in csv.DictReader(StringIO(result.stdout.decode()), delimiter="\t"):
        if word["level"] != "5" or not word["text"].strip():
            continue
        dx, dy, w, h = (int(word[key]) for key in ("left", "top", "width", "height"))
        boxes.append([max(left, left + dx // 3 - 2), max(top, top + dy // 3 - 2),
                      min(right, left + (dx + w + 2) // 3 + 2),
                      min(bottom, top + (dy + h + 2) // 3 + 2)])
    return boxes


def suggest_pins(pdf, annotation):
    """Propose pin positions for the standard-size KiCad RC symbols."""
    return probe_pins(np.asarray(review_image(pdf, annotation)) < 190, annotation["symbol_boxes"])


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
        if max(w, h) < 1.4 * min(w, h) or max(w, h) > 40:
            raise ValueError("Expected an orthogonal, standard-size KiCad RC body.")
        horizontal = (w > h) == (kind == "R")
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


def propose_scan(pdf, annotation):
    """Build an evidence report from a selected region and named wire anchors."""
    image = review_image(pdf, annotation)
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
    report = propose_with_alignment(image, (left, top, right, bottom), anchors, metadata)
    crosscheck_native_labels(pdf, image, report)
    return report


def propose_with_alignment(image, region, anchors, metadata):
    left, top, right, bottom = region
    original = propose_aligned(image, region, anchors, metadata)
    if "draft_review" in original:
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


def propose_aligned(image, region, anchors, metadata, *, ocr_image=None):
    from scripts.raster_rc_geometry import locate_symbols

    left, top, right, bottom = region
    bodies = [{"kind": kind, "box": [left + x, top + y, left + x + w, top + y + h]}
              for kind, (x, y, w, h) in locate_symbols(np.asarray(image.crop((left, top, right, bottom))), 144)]
    if sorted(body["kind"] for body in bodies) != ["C", "R"]:
        return {**metadata, "status": "unresolved_symbols", "symbols": bodies}
    ink = np.asarray(image) < 190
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
    report = {**metadata, "status": "needs_review", "components": components}
    draft = draft_components(components)
    if (draft is None and all(len(pin["candidate_paths"]) == 1 for part in components for pin in part["pins"])):
        # Retry incomplete text only when the geometry supports a unique route at every pin.
        alternate = read_fields(text_image, field_annotation, alternate_scale=True)
        candidates = [{**part, "fields": fields} for part, fields in zip(components, alternate)]
        draft = draft_components(candidates)
        if draft is not None:
            report["components"] = candidates
    if draft is not None:
        report["draft_review"] = {**metadata, "confirmed": False, "components": draft}
    elif 60 <= (source_dpi := image.info.get("source_dpi", 144)) <= 105:
        recover_low_dpi_fields(text_image, components, source_dpi)
    return report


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
