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
            ):
                crop = crop[:, :a]
                unit = "Ω"
        if not crop.any():
            continue
        crops.append((crop, list(map(int, [x, y, x + w, y + h])), unit))
        if len(crops) > 32:
            return []
    return crops


def read_strip(crops, height):
    """One bounded OCR invocation per scale, keeping row ownership by position."""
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
            "tessedit_char_whitelist=0123456789.AVmKkΩ",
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
            rows[index] += row["text"].strip()
    return rows


def supports_token(crop, token):
    """Check independent ink evidence for dropped digits and inserted decimal points."""
    glyphs = sorted(cv2.connectedComponentsWithStats(crop)[2][1:], key=lambda g: g[0])
    if len(token) != len(glyphs):
        return False
    height = max(g[3] for g in glyphs)
    for char, (x, y, w, h, area) in zip(token, glyphs):
        if char == ".":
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


def suggest_readings(ink, shapes):
    for shape in shapes:
        if shape["kind"] == "source candidate" and (hint := source_mark(ink, shape)):
            shape["polarity_hint"] = hint
    crops = captions(ink, shapes)
    if not crops:
        return
    options = {}
    for (crop, box, unit), a, b in zip(crops, read_strip(crops, 42), read_strip(crops, 54)):
        if not a or a != b:
            continue
        token = a + unit
        match = re.fullmatch(r"([1-9]\d{0,5}|0)(?:\.(\d+))?([kKΩ]|m?[AV])", token)
        if not match or not supports_token(crop, a):
            continue
        kind = "resistor" if token[-1] in "kKΩ" else "source candidate"
        value = (
            value_si(token, kind)
            if kind == "resistor"
            else float(token[:-1].rstrip("m")) * (0.001 if token[-2] == "m" else 1)
        )
        if not value:
            continue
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
            options.setdefault(choices[0][1], []).append({"text": token, "box": box, "value_si": value})
    for index, hints in options.items():
        if len(hints) == 1:
            shapes[index]["value_hint"] = hints[0]
