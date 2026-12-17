"""Local handwriting hints. Never populate the operator's electrical review."""

import csv
from io import BytesIO
from math import hypot
import os
import re
import subprocess

import cv2
import numpy as np
from PIL import Image

from circuit2dsp.inspection_labels import center, value_si


def source_mark(ink, shape):
    """Pair an isolated cross and dash or find the narrow tail of an arrow."""
    pins = shape["pins"]
    if len(pins) != 2 or not all(p["net"] for p in pins) or pins[0]["net"] == pins[1]["net"]:
        return None
    mark = source_symbol(ink, shape)
    if mark:
        label, index = mark
        return {"mark": label, "first": pins[index]["net"]}


def source_symbol(ink, shape):
    """Identify an isolated polarity sign or arrow before assigning wire groups."""
    x, y, u, v = shape["box"]
    pins = shape["pins"]
    if x < 0 or y < 0:
        return None
    crop = ink[y:v, x:u]
    span = min(crop.shape)
    if span < 30:
        return None
    points = np.array([p["point"] for p in pins], float)
    axis = points[1] - points[0]
    axis /= max(1, np.linalg.norm(axis))
    _, groups, stats, _ = cv2.connectedComponentsWithStats(crop)
    marks = []
    for i, (a, b, w, h, area) in enumerate(stats[1:], 1):
        if min(a, b, u - x - a - w, v - y - b - h) < span * 0.055 or area < span**2 * 0.004:
            continue
        dy, dx = np.nonzero(groups == i)
        xy = np.column_stack((dx + x, dy + y)) - center(shape["box"])
        along = xy @ axis
        across = xy @ [-axis[1], axis[0]]
        marks.append((along, across, float(np.mean(along)), min(w, h), max(w, h)))
    if len(marks) == 2:
        plus, minus = sorted(marks, key=lambda m: m[3], reverse=True)
        if (
            plus[2] * minus[2] < 0
            and abs(plus[2] - minus[2]) > 0.28 * span
            and 0.15 * span < plus[3] < 0.55 * span
            and all(0.13 * span < m[4] < 0.58 * span for m in marks)
            and minus[3] < 0.45 * plus[3]
        ):
            return "positive", int(plus[2] > 0)
    if len(marks) == 1:
        along, across = marks[0][:2]
        length = np.ptp(along)
        if length < 0.45 * span or min(along) * max(along) >= 0:
            return None
        left = np.ptp(across[along < min(along) + 0.29 * length])
        right = np.ptp(across[along > max(along) - 0.29 * length])
        if max(left, right) > 0.17 * span and min(left, right) < 0.55 * max(left, right):
            return "arrow tail", int(left > right)
    return None


def open_omega(glyph):
    """Look for a round arch, a gap between the feet and a foot on each side."""
    h, w = glyph.shape
    band = glyph[-max(2, h // 5) :].any(axis=0)
    middle = glyph[h // 3 : 2 * h // 3].any(axis=0)
    return (
        band[: w // 5].any()
        and band[-w // 5 :].any()
        and not band[2 * w // 5 : 3 * w // 5].all()
        and glyph[: h // 4, w // 3 : 2 * w // 3].any()
        and middle[: w // 3].any()
        and middle[-w // 3 :].any()
        and not middle[2 * w // 5 : 3 * w // 5].any()
    )


def captions(ink, shapes):
    """Isolate small disconnected pen marks, then group nearby glyphs by row."""
    _, groups, stats, _ = cv2.connectedComponentsWithStats(ink)
    keep = (stats[:, 4] >= 4) & (stats[:, 3] <= 90) & (stats[:, 2] < 120)
    keep[0] = False
    text = keep[groups].astype(np.uint8)
    for s in shapes:
        x, y, u, v = s["box"]
        text[y : v + 1, x : u + 1] = 0
    bands = cv2.dilate(text, np.ones((5, 26), np.uint8))
    crops = []
    for x, y, w, h, area in cv2.connectedComponentsWithStats(bands)[2][1:]:
        if not (16 <= h <= 96 and 40 <= w <= 260 and area > 300):
            continue
        crop = text[y : y + h, x : x + w]
        # A wide open arch with feet is commonly misread as a trailing 2.
        glyphs = cv2.connectedComponentsWithStats(crop)[2][1:]
        a, b, width, height, _ = max(glyphs, key=lambda g: g[0] + g[2])
        unit = ""
        if len(glyphs) >= 2 and width >= 0.90 * height and height > h * 0.5:
            glyph = crop[b : b + height, a : a + width]
            ends = np.flatnonzero(glyph[-height // 3 :].any(axis=0))
            if (
                len(ends)
                and np.ptp(ends) > 0.85 * width
                and not glyph[-max(1, height // 8) :, width // 2].any()
                and not glyph[: height // 3, : width // 6].any()
                and not glyph[: height // 3, -width // 6 :].any()
            ) or open_omega(glyph):
                crop = crop[:, :a]
                unit = "Ω"
        if not crop.any():
            continue
        crops.append((crop, list(map(int, [x, y, x + w, y + h])), unit))
        if len(crops) > 32:
            return []
    return crops


def separate_voltage(crop):
    """Find a voltage suffix joined to the previous digit only at the baseline."""
    _, groups, stats, _ = cv2.connectedComponentsWithStats(crop)
    glyphs = sorted(enumerate(stats[1:], 1), key=lambda g: g[1][0])
    if not glyphs:
        return None
    index, (x, y, w, h, _) = glyphs[-1]
    if h < 14 or not 1.35 * h <= w <= 2.25 * h:
        return None
    ink = groups[y : y + h, x : x + w] == index
    # Locate a narrow band of ink spanning a clear valley between the tops.
    bridge = (~ink[: int(0.70 * h)].any(axis=0)) & (ink.sum(axis=0) <= 0.18 * h)
    columns = np.arange(w)
    bridge &= (columns >= 0.35 * w) & (columns <= 0.63 * w)
    runs = np.flatnonzero(np.diff(np.r_[False, bridge, False])).reshape(-1, 2)
    gaps = [(a, b) for a, b in runs if b - a >= 0.12 * h]
    if len(gaps) != 1:
        return None
    a, b = gaps[0]
    unit = ink[:, b:]
    unit = unit[unit.any(axis=1)]
    height, width = unit.shape
    if height < 0.5 * h or not 0.5 * height <= width <= 1.35 * height:
        return None
    # The two arms of a V must converge to one central foot.
    top = unit[: height // 4].any(axis=0)
    foot = np.flatnonzero(unit[-max(1, height // 10) :].mean(axis=0) > 0.5)
    if not (
        top[: width // 4].any()
        and top[-width // 4 :].any()
        and not top[width // 3 : 2 * width // 3].any()
        and len(foot)
        and np.ptp(foot) < 0.50 * width
        and 0.27 * width < np.mean(foot) < 0.73 * width
    ):
        return None
    # Add white space between the remaining strokes without altering the ink.
    digits = crop[:, : x + (a + b) // 2]
    spans = np.flatnonzero(np.diff(np.r_[False, digits.any(axis=0), False])).reshape(-1, 2)
    if not 1 <= len(spans) <= 6:
        return None
    pad = max(1, round(0.21 * h))
    return np.hstack([np.pad(digits[:, a:b], ((0, 0), (pad, pad))) for a, b in spans])


def separate_digits(crop):
    """Split two or three tall strokes joined only by thin bridges."""
    _, groups, stats, _ = cv2.connectedComponentsWithStats(crop)
    wide = [
        (i, x, y, w, h)
        for i, (x, y, w, h, _) in enumerate(stats[1:], 1)
        if h >= 16 and 1.2 * h <= w <= 2.85 * h
    ]
    if len(wide) != 1:
        return None
    i, x, y, w, h = wide[0]
    ink = groups[y : y + h, x : x + w] == i
    thin = ink.sum(axis=0) <= 0.14 * h
    runs = np.flatnonzero(np.diff(np.r_[False, thin, False])).reshape(-1, 2)
    count = 2 if w <= 1.95 * h else 3
    margin = w * (0.24 if count == 2 else 0.14)
    bridges = [(a, b) for a, b in runs if a > margin and b < w - margin and b - a >= 0.08 * h]
    if len(bridges) != count - 1:
        return None
    start = 0
    for a, b in [*bridges, (w, w)]:
        side = ink[:, start:a]
        if count == 3 and not 0.38 * h <= a - start <= 1.1 * h:
            return None
        if side.any(axis=1).sum() < 0.8 * h or cv2.connectedComponents(side.astype(np.uint8))[0] != 2:
            return None
        start = b
    cuts = [x + (a + b) // 2 for a, b in bridges]
    return np.insert(crop, np.repeat(cuts, max(2, h // 5)), 0, axis=1)


def read_strip(crops, height, *, reactive=False, extended=False):
    """One bounded OCR invocation per scale, keeping row ownership by position."""
    alphabet = "0123456789.,AVmMKkRΩ" + ("FHpnuµμ" if reactive else "")
    if extended:
        alphabet += "Ohms" if reactive else "uµμOhms"
    stride = 96
    sheet = np.zeros((stride * len(crops), 420), np.uint8)
    for i, (crop, _, _) in enumerate(crops):
        width = max(1, min(390, round(crop.shape[1] * height / crop.shape[0])))
        y = stride * i + (stride - height) // 2
        sheet[y : y + height, 10 : 10 + width] = cv2.resize(crop * 255, (width, height))
    data = BytesIO()
    Image.fromarray(255 - sheet).save(data, format="PNG")
    result = subprocess.run(
        [
            "tesseract",
            "stdin",
            "stdout",
            "--psm",
            "6",
            "-c",
            "tessedit_char_whitelist=" + alphabet,
            "tsv",
        ],
        input=data.getvalue(),
        capture_output=True,
        check=True,
        timeout=10,
        env={**os.environ, "OMP_THREAD_LIMIT": "1"},
    )
    rows = [""] * len(crops)
    for row in csv.DictReader(
        result.stdout.decode().splitlines(), delimiter="\t", quoting=csv.QUOTE_NONE
    ):
        if row["level"] == "5":
            index = int(row["top"]) // stride
            if 0 <= index < len(rows):
                rows[index] += row["text"].strip()
    return rows


def supports_token(crop, token):
    """Check independent ink evidence for dropped digits and inserted decimal points."""
    glyphs = sorted(cv2.connectedComponentsWithStats(crop)[2][1:], key=lambda g: g[0])
    if glyphs and len(glyphs) == len(token) + 1:
        # A small speck above the first glyph cannot be a baseline decimal.
        x, y, w, h, area = glyphs[0]
        if area <= 6 and max(w, h) <= 3 and y + h < crop.shape[0] * 0.35 and x + w <= glyphs[1][0]:
            glyphs = glyphs[1:]
    if not token or len(token) != len(glyphs):
        return False
    height = max(g[3] for g in glyphs)
    for char, (x, y, w, h, area) in zip(token, glyphs):
        if char in ".,":
            if max(w, h) > height * 0.30 or y < crop.shape[0] * 0.55 or min(w, h) < max(w, h) * 0.6:
                return False
        elif h < height * 0.42:
            return False
        elif char == "1" and w > 0.70 * h:
            # Wide hooked strokes with a foot can be a handwritten 2.
            return False
        elif char == "4":
            # A handwritten 1 with a slanted entry is often read as a 4.
            # A 4 must have a crossbar spanning its upright.
            if w < h * 0.5 or np.max(crop[y : y + h, x : x + w].sum(axis=1)) < 0.8 * w:
                return False
    return True


def reading(token):
    """Require an explicit unit or an unambiguous embedded resistor multiplier."""
    if len(token) > 16:
        return None
    if token.startswith((".", ",")):
        token = "0" + token
    number = r"(?:[1-9]\d{0,5}|0)(?:[.,]\d+)?"
    token = re.sub(r"(?<=\d)([kKM]?)(?i:ohms?)$", r"\1Ω", token)
    if re.fullmatch(number + r"[uµμ][AV]", token):
        value = float(token[:-2].replace(",", ".")) * 1e-6
        return ("source candidate", value) if value else None
    if re.fullmatch(number + r"m?[AV]", token):
        value = float(token[:-1].rstrip("m").replace(",", ".")) * (0.001 if token[-2] == "m" else 1)
        return ("source candidate", value) if value else None
    for kind, suffix in (
        ("resistor", r"(?:[kK]Ω?|M?Ω)"),
        ("capacitor", r"[pnuµμm]?F"),
        ("inductor", r"[nuµμm]?H"),
    ):
        embedded = re.fullmatch(
            {
                "resistor": r"\d{1,6}[RkKM]\d{1,4}Ω?",
                "capacitor": r"\d{1,6}[pnuµμm]\d{1,4}F",
                "inductor": r"\d{1,6}[nuµμm]\d{1,4}H",
            }[kind],
            token,
        )
        if embedded or re.fullmatch(number + suffix, token):
            value = value_si(token, kind)
            if value:
                return kind, value


def consensus(crop, a, b):
    if a == b:
        return a
    # OCR may omit a thin leading 1. Restore it only when the other pass
    # contains it and the crop has exactly one extra tall, narrow stroke.
    short, long = sorted([a, b], key=len)
    if short and long == "1" + short:
        glyphs = cv2.connectedComponentsWithStats(crop)[2][1:]
        if len(glyphs) == len(long):
            x, y, w, h, area = min(glyphs, key=lambda g: g[0])
            if w <= 0.22 * h and h >= 0.70 * crop.shape[0] and area >= 0.35 * w * h:
                return long
    return ""


def suggest_readings(ink, shapes, angle=None):
    for shape in shapes:
        if shape["kind"] == "source candidate" and (hint := source_mark(ink, shape)):
            shape["polarity_hint"] = hint
    crops = captions(ink, shapes)
    if not crops:
        return
    reactive = any(s["kind"] in ("capacitor", "inductor") for s in shapes)
    options = {}
    batches = [crops]
    # Only split strokes before a separately identified resistance unit.
    pairs = [
        (digits, box, unit)
        for crop, box, unit in crops
        if unit == "Ω" and (digits := separate_digits(crop)) is not None
    ]
    if pairs:
        batches.append(pairs)
    # Use this fallback only for sources. A resistance arch cannot be a V.
    if any(s["kind"] == "source candidate" for s in shapes):
        separated = [
            (digits, box, "V")
            for crop, box, unit in crops
            if not unit and (digits := separate_voltage(crop)) is not None
        ]
        if separated:
            batches.append(separated)
    if angle is not None:
        # Level individual labels on a padded canvas. Preserve the original
        # image coordinates for association and review.
        leveled = []
        for crop, box, unit in crops:
            h, w = crop.shape
            side = int(hypot(w, h)) + 4
            transform = cv2.getRotationMatrix2D((w / 2, h / 2), angle, 1.0)
            transform[:, 2] += [(side - w) / 2, (side - h) / 2]
            mask = cv2.warpAffine(crop, transform, (side, side), flags=cv2.INTER_NEAREST)
            x, y, w, h = cv2.boundingRect(mask)
            normalized = mask[max(0, y - 2) : y + h + 2, max(0, x - 2) : x + w + 2]
            leveled.append((normalized if w and h else crop, box, unit))
        batches.append(leveled)
    # Additional letters change Tesseract's digit hypotheses. Run the
    # extended alphabet only for still unassigned, multi-glyph captions.
    primary_count = len(batches)
    for i in range(primary_count + 1):
        extended = i == primary_count
        if extended:
            if not any(j not in options and item["kind"] in ("resistor", "source candidate")
                       for j, item in enumerate(shapes)):
                break
            primary_indices = set(options)
            claimed = {box for hints in options.values() for box, _ in hints}
            batch = [
                (crop, box, unit) for crop, box, unit in crops
                if not unit and tuple(box) not in claimed and cv2.connectedComponents(crop)[0] >= 4
            ]
            if not batch:
                break
        else:
            batch = batches[i]
        for (crop, box, unit), a, b in zip(
            batch, read_strip(batch, 42, reactive=reactive, extended=extended),
            read_strip(batch, 54, reactive=reactive, extended=extended)
        ):
            word = consensus(crop, a, b)
            token = word + unit
            if extended and not re.search(r"(?:[Oo]hms?|[uµμ][AV])$", token):
                continue
            parsed = reading(token)
            if not parsed or not supports_token(crop, word):
                continue
            kind, value = parsed
            x, y = center(box)
            choices = []
            for index, item in enumerate(shapes):
                if item["kind"] != kind:
                    continue
                u, v = center(item["box"])
                distance = hypot(x - u, y - v)
                if distance < 3.5 * (box[3] - box[1]):
                    choices.append((distance, index))
            choices.sort()
            if choices and (len(choices) == 1 or choices[1][0] > 1.4 * choices[0][0]):
                if extended and choices[0][1] in primary_indices:
                    continue
                mark = shapes[choices[0][1]].get("polarity_hint")
                if mark and token.endswith("V") != (mark["mark"] == "positive"):
                    continue
                key = (tuple(box), token)
                options.setdefault(choices[0][1], {})[key] = {
                    "text": token,
                    "box": box,
                    "value_si": value,
                }
    for index, hints in options.items():
        if len(hints) == 1:
            shapes[index]["value_hint"] = next(iter(hints.values()))
