"""Bounded raster evidence for schematic review. Original pixels stay untouched."""

from collections import defaultdict
import csv
import os
import subprocess
from io import BytesIO
from math import hypot

import cv2
import numpy as np
from PIL import Image

from circuit2dsp.inspection_labels import associate, center, labels
from circuit2dsp.inspection_sketch import (
    ellipses,
    level_text,
    paper_mask,
    restore_box,
    sketch_shapes,
    wire_angle,
)
from circuit2dsp.inspection_vector import part
from circuit2dsp.inspection_wires import trace_wires
from circuit2dsp.sketch_wires import sketch_graph
from scripts.passive_scan import coils, runs
from scripts.raster_rc_geometry import locate_symbols
from scripts.review_raster_rc import normalize_scan


def binarize(image):
    gray = np.asarray(normalize_scan(image.convert("L")))
    # Local paper contrast preserves pencil marks in shadow.
    paper = cv2.dilate(gray, np.ones((23, 23), np.uint8))
    corrected = cv2.divide(gray, np.maximum(paper, 40), scale=255)
    return (
        cv2.adaptiveThreshold(
            corrected, 1, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 31, 14
        )
    ).astype(np.uint8)


def read_words(ink, shapes, lines, *, correct_angle=False):
    text = ink.copy()
    for x, y, u, v in lines:
        cv2.line(text, (x, y), (u, v), 0, 5)
    for entry in shapes:
        a, b, c, d = entry["box"]
        text[b : d + 1, a : c + 1] = 0
    if text.sum() < 12:
        return []
    inverse = None
    if correct_angle:
        text, inverse = level_text(text, lines)
    words = []
    for scale in [2, 3]:
        # Cap each recognition pass even for a large phone photo.
        if text.size * scale**2 > 7500000:
            continue
        data = BytesIO()
        Image.fromarray(255 - 255 * text).resize(
            (text.shape[1] * scale, text.shape[0] * scale), Image.Resampling.BICUBIC
        ).save(data, format="PNG")
        result = subprocess.run(
            ["tesseract", "stdin", "stdout", "--psm", "11", "tsv"],
            input=data.getvalue(),
            capture_output=True,
            check=True,
            timeout=10,
            env={**os.environ, "OMP_THREAD_LIMIT": "1"},
        )
        rows = csv.DictReader(
            result.stdout.decode().splitlines(), delimiter="\t", quoting=csv.QUOTE_NONE
        )
        for row in rows:
            token = (row.get("text") or "").strip()
            if row["level"] != "5" or not 1 <= len(token) <= 32 or float(row["conf"]) < 20:
                continue
            x, y, w, h = (int(row[key]) / scale for key in ("left", "top", "width", "height"))
            if h < 5 or w < 2:
                continue
            box = [round(x), round(y), round(x + w), round(y + h)]
            old = next(
                (
                    a
                    for a in words
                    if hypot(center(a["box"])[0] - x - w / 2, center(a["box"])[1] - y - h / 2) < 0.5 * h
                ),
                None,
            )
            if old:
                if old["text"].replace("K", "k") != token.replace("K", "k"):
                    old["conflict"] = True
                continue
            words.append({"text": token, "box": box})
            if len(words) > 500:
                raise ValueError("Crop the scan to fewer labels.")
    if inverse is not None:
        for word in words:
            word["box"] = restore_box(word["box"], inverse, ink.shape)
        words = [w for w in words if w["box"][2] > w["box"][0] and w["box"][3] > w["box"][1]]
    return words


def oscillating_edges(contour):
    """Find a repeating zigzag even when leads and letters share a contour."""
    for epsilon in (2, 4):
        poly = cv2.approxPolyDP(contour, epsilon, False).reshape(-1, 2)
        if len(poly) < 7 or len(poly) > 2000:
            continue
        for vertical in [False, True]:
            vertices = poly[:, ::-1] if vertical else poly
            x, y = vertices.T
            dx, dy = np.diff(x), np.diff(y)
            steps = (abs(dy) >= 4) & (abs(dy) <= 47) & (abs(dx) >= 1) & (abs(dx) <= 28)
            pattern = steps[1:] & steps[:-1] & (dx[1:] * dx[:-1] > 0) & (dy[1:] * dy[:-1] < 0)
            indexes = np.flatnonzero(np.diff(np.r_[False, pattern, False]))
            for first, last in indexes.reshape(-1, 2):
                if not 4 <= last - first <= 14:
                    continue
                chain = vertices[first : last + 2]
                low, high = chain.min(axis=0), chain.max(axis=0)
                span, height = high - low
                if not 16 <= span <= 180 or not 1.2 <= span / height <= 7.5:
                    continue
                # Both alternating edges should follow approximately parallel lines.
                spread = abs(dy[first : last + 1])
                if np.quantile(spread, 0.25) < 0.40 * np.quantile(spread, 0.75):
                    continue
                left, top = map(int, low)
                right, bottom = map(int, high)
                axis = (top + bottom) // 2
                if vertical:
                    yield part("resistor", [top, left, bottom, right], [(axis, left), (axis, right)])
                else:
                    yield part("resistor", [left, top, right, bottom], [(left, axis), (right, axis)])


def radial_shapes(contour, ink):
    x, y, w, h = cv2.boundingRect(contour)
    if min(w, h) < 12 or max(w, h) > 180 or not 0.58 < w / h < 1.65:
        return
    area = abs(cv2.contourArea(contour)) / (w * h)
    cx, cy = x + w // 2, y + h // 2
    box = [x, y, x + w - 1, y + h - 1]
    poly = cv2.approxPolyDP(cv2.convexHull(contour), 0.07 * max(w, h), True).reshape(-1, 2)
    if len(poly) == 3 and 0.32 < area < 0.59:
        for index in range(3):
            tip, first, last = np.roll(poly, index, axis=0).tolist()
            if abs(first[0] - last[0]) > w * 0.15 or abs(tip[1] - cy) > h * 0.17:
                continue
            left = (first[0] + last[0]) // 2
            sign = 1 if left < cx else -1

            def lead(px, py, direction):
                a, b = sorted([px + direction * 3, px + direction * 11])
                return ink[max(0, py - 4) : py + 5, max(0, a) : b].sum() >= 4 if a >= 0 else False

            terminals = [(left, y + h // 5), (left, y + 4 * h // 5), tip]
            if all(lead(a, b, -sign) for a, b in terminals[:2]) and lead(*tip, sign):
                yield part("op-amp", box, terminals)
            elif lead(left, cy, -sign) and lead(*tip, sign):
                yield part("diode", box, [(left, cy), tip])
            break
    if 0.69 <= area <= 0.82 and len(contour) >= 12 and 34 <= w <= 120 and 0.8 < w / h < 1.22:
        sides = []
        for px, py, a, b in [
            (cx, y, 0, -1),
            (cx, y + h - 1, 0, 1),
            (x, cy, -1, 0),
            (x + w - 1, cy, 1, 0),
        ]:
            u, v = px + a * 8, py + b * 8
            if ink[max(0, v - 4) : v + 5, max(0, u - 4) : u + 5].sum() >= 5:
                sides.append((px, py))
        if len(sides) == 2 and (sides[0][0] == sides[1][0] or sides[0][1] == sides[1][1]):
            yield part("source candidate", box, sides)


def inline_symbols(ink):
    """Read coils in either direction and battery cells with unequal plates."""
    for vertical, mask in enumerate((ink, ink.T)):
        strips = runs(mask, 10)
        if len(strips) > 200:
            continue
        for flipped, oriented in enumerate((mask, mask[::-1])):
            for coil in coils(oriented):
                x, y, u, v = coil["box"]
                cy = (y + v) // 2
                if flipped:
                    cy = mask.shape[0] - 1 - cy
                if vertical:
                    yield part("inductor", [cy - 6, x, cy + 6, u], [(cy, x), (cy, u)])
                else:
                    yield part("inductor", [x, cy - 6, u, cy + 6], [(x, cy), (u, cy)])
        for i, (x, u, y) in enumerate(strips):
            if u - x > 55 or y < 8:
                continue
            for a, c, b in strips[i + 1 :]:
                if not 4 <= b - y <= 16 or c - a > 55 or b + 8 >= len(mask):
                    continue
                if abs(a + c - x - u) > 4 or not 1.5 < max(c - a, u - x) / min(c - a, u - x) < 2.4:
                    continue
                mid = (a + c + x + u + 2) // 4
                band = mask[:, mid - 2 : mid + 3]
                if not band[y - 8 : y].any(axis=1).all() or not band[b : b + 8].any(axis=1).all():
                    continue
                if band[y + 1 : b].any(axis=1).all():
                    continue
                pair = [(mid, y - 1), (mid, b + 1)]
                box = [min(x, a), y - 1, max(u, c), b + 1]
                if vertical:
                    box = [box[1], box[0], box[3], box[2]]
                    pair = [(v, u) for u, v in pair]
                yield part("cell", box, pair)


def fit_resistor(shape, ink):
    """Align contour estimates with the actual strokes on both sides."""
    x, y, u, v = shape["box"]
    vertical = v - y > u - x
    if vertical:
        x, y, u, v = y, x, v, u
        ink = ink.T
    if x < 8 or u + 9 >= ink.shape[1]:
        return
    rows = []
    for edge, sign in [(x, -1), (u, 1)]:
        found = None
        for delta in range(min(14, (u - x) // 2)):
            end = edge + sign * delta
            if end < 8 or end + 9 >= ink.shape[1]:
                break
            strip = ink[y : v + 1, end + sign * np.arange(1, 9)]
            choices = np.flatnonzero(strip.all(axis=1))
            if len(choices):
                found = round(float(np.median(choices))) + y
                break
        if found is None:
            return
        rows.append(found)
    first, last = rows
    if abs(first - last) > max(4, (v - y) // 2):
        return
    axis = (first + last) // 2
    reach = max(axis - y, v - axis)
    y, v = max(0, axis - reach), min(len(ink) - 1, axis + reach)
    shape["box"] = [y, x, v, u] if vertical else [x, y, u, v]
    shape["pins"] = [{"point": [b, a] if vertical else [a, b]} for a, b in [(x, first), (u, last)]]


def passive_evidence(image):
    """Reuse pin paths and per-field OCR for supported unrotated filters."""
    from circuit2dsp.inspection_labels import value_si
    from scripts.passive_scan import propose

    try:
        result = propose(normalize_scan(image.convert("L")), "")
    except ValueError:
        return None
    if "deskew" in result:
        return None  # Overlay coordinates must refer to the original page.
    parts, wires = [], []
    for source in result["components"]:
        kind = {"R": "resistor", "L": "inductor", "C": "capacitor"}[source["kind"]]
        item = part(kind, source["box"], [])
        for key, name in (("id", "id"), ("value", "text")):
            field = source["fields"][key]
            token = field["candidate"]
            if token:
                item[name] = token
                for observation in field["readings"]:
                    if observation["candidate"] == token:
                        item["label_box" if key == "id" else "value_box"] = observation["box"]
                        break
                if key == "value":
                    item["value_si"] = value_si(token, kind)
        parts.append(item)
        for terminal in source["pins"]:
            route = terminal["candidate_paths"][0]
            item["pins"].append({"point": terminal["point"], "net": route["net"]})
            for first, last in zip(route["path"], route["path"][1:]):
                wires.append({"net": route["net"], "line": [*min(first, last), *max(first, last)]})
    ports = [{"label": name, "point": point} for name, point in result["net_anchors"].items()]
    ink = np.asarray(image.convert("L")) < 190
    graph = trace_wires(
        [w["line"] for w in wires], [], lambda x, y: has_dot(ink, x, y), tolerance=1, gap_limit=8
    )
    return {
        "mode": "passive scan",
        "components": parts,
        "ports": ports,
        "wires": wires,
        "possible_gaps": [],
        "contacts": graph["contacts"],
    }


def contact_shapes(contours, ink):
    """Find open switch blades between hollow contacts and optional second throws."""
    contacts = []
    for contour in contours:
        x, y, w, h = cv2.boundingRect(contour)
        if not 4 <= min(w, h) <= max(w, h) <= 19 or not 0.72 < w / h < 1.4:
            continue
        if cv2.contourArea(contour) / (w * h) < 0.48:
            continue
        point = (x + w // 2, y + h // 2)
        if ink[point[1], point[0]] == 0 and not any(
            hypot(a - point[0], b - point[1]) < 4 for a, b, _ in contacts
        ):
            contacts.append((*point, max(w, h) // 2))
        if len(contacts) > 80:
            return
    for vertical, mask in enumerate((ink, ink.T)):
        points = [(b, a, r) if vertical else (a, b, r) for a, b, r in contacts]
        # A connector row needs at least three aligned hollow contacts with leads on one side.
        for x, y, r in points:
            bank = sorted((b, a, s) for a, b, s in points if abs(a - x) <= 1 and abs(r - s) <= 1)
            if not 3 <= len(bank) <= 24 or y != bank[0][0]:
                continue
            spacing = np.diff([b for b, _, _ in bank])
            if spacing.min() < 2 * r + 2 or spacing.max() > 1.2 * spacing.min():
                continue
            for side in [-1, 1]:
                if x + side * (r + 16) >= mask.shape[1] or x + side * (r + 16) < 0:
                    continue
                if all(
                    mask[b - 2 : b + 3, a + side * np.arange(r + 3, r + 14)].any(axis=0).all()
                    for b, a, _ in bank
                ):
                    pins = [(a + side * (s + 2), b) for b, a, s in bank]
                    box = [x - r - 2, y - r - 2, x + r + 2, bank[-1][0] + r + 2]
                    if vertical:
                        pins = [(v, u) for u, v in pins]
                        box = [box[1], box[0], box[3], box[2]]
                    yield part("connector", box, pins)
                    break
        for x, y, r in points:
            for u, v, s in points:
                if not 20 <= abs(x - u) <= 96 or abs(y - v) > 30:
                    continue
                sign = 1 if u > x else -1
                if x - sign * (r + 8) < 0 or x - sign * (r + 8) >= mask.shape[1]:
                    continue
                if not mask[y - 2 : y + 3, x - sign * np.arange(r + 3, r + 9)].any(axis=0).all():
                    continue
                # Sample the visible lever from the pivot to near the opposite contact.
                for slope in (-0.65, -0.5, -0.35, -0.25, 0.25, 0.35, 0.5, 0.65):
                    steps = np.arange(r + 3, round(abs(u - x) * 0.78))
                    if len(steps) < 6:
                        continue
                    rows = np.rint(y + slope * steps).astype(int)
                    if rows.min() < 2 or rows.max() + 2 >= len(mask):
                        continue
                    if (
                        mask[rows[:, None] + np.arange(-2, 3), (x + sign * steps)[:, None]]
                        .any(axis=1)
                        .mean()
                        < 0.9
                    ):
                        continue
                    throws = [
                        (a, b)
                        for a, b, _ in points
                        if abs(a - u) <= 3 and abs(b - y) <= abs(u - x) * 0.7
                    ]
                    if not 1 <= len(throws) <= 2 or (len(throws) == 1 and abs(v - y) > 3):
                        continue
                    pins = [(x, y), *throws]
                    reach = round(y + slope * abs(u - x))
                    if vertical:
                        pins = [(b, a) for a, b in pins]
                    xs, ys = zip(*pins, (reach, u) if vertical else (u, reach))
                    box = [
                        max(0, min(xs) - r),
                        max(0, min(ys) - r),
                        min(ink.shape[1] - 1, max(xs) + s),
                        min(ink.shape[0] - 1, max(ys) + s),
                    ]
                    yield part("selector" if len(throws) == 2 else "switch", box, pins)
                    break


def detect_wiper(shape, ink):
    """Require a perpendicular stem and two arrowhead wings toward the resistor."""
    x, y, u, v = shape["box"]
    vertical = v - y > u - x
    if vertical:
        ink = ink.T
        x, y, u, v = y, x, v, u
    mid = (x + u) // 2
    if mid < 9 or mid + 9 >= ink.shape[1]:
        return
    for edge, sign in ((y, -1), (v, 1)):
        if not 0 <= edge + sign * 24 < len(ink):
            continue
        for offset in (0, 1, -1, 2, -2):
            axis = mid + offset
            stem = ink[edge + sign * np.arange(2, 23), axis]
            if not stem.all():
                continue
            if all(
                ink[edge + sign * (step + 1) + np.arange(-2, 3), axis + side * step].any()
                for side in (-1, 1)
                for step in range(2, 6)
            ):
                shape["kind"] = "potentiometer"
                pin = [axis, edge + sign * 9]
                shape["pins"].append(
                    {"point": pin[::-1] if vertical else pin, "role": "wiper candidate"}
                )
                return


def source_circles(ink):
    """Look for circles with interior ink and two or three external leads."""
    if min(ink.shape) < 100 or ink.mean() > 0.13:
        return
    smooth = cv2.GaussianBlur(ink * 255, (5, 5), 1.4)
    circles = cv2.HoughCircles(
        smooth, cv2.HOUGH_GRADIENT, 1.4, 42, param1=110, param2=33, minRadius=20, maxRadius=85
    )
    if circles is None:
        return
    theta = np.arange(72) * np.pi / 36
    for x, y, r in np.rint(circles[0, :60]).astype(int).tolist():
        if min(x, y, ink.shape[1] - x, ink.shape[0] - y) < r + 3:
            continue
        radii = r + np.arange(-5, 6)[:, None]
        xs = np.rint(x + radii * np.cos(theta)).astype(int).clip(0, ink.shape[1] - 1)
        ys = np.rint(y + radii * np.sin(theta)).astype(int).clip(0, ink.shape[0] - 1)
        if ink[ys, xs].any(axis=0).mean() < 0.83:
            continue
        inner = r // 2
        if ink[y - inner : y + inner, x - inner : x + inner].sum() < r // 2:
            continue
        outer = []
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            axis = ink if dx else ink.T
            cx, cy = (x, y) if dx else (y, x)
            if min(cx, axis.shape[1] - cx) <= r + 15:
                continue
            strip = axis[cy - inner : cy + inner, cx + (dx or dy) * np.arange(r + 4, r + 15)]
            rows = np.flatnonzero(strip.sum(axis=1) >= 9)
            for run in np.split(rows, np.flatnonzero(np.diff(rows) > 1) + 1):
                if len(run):
                    row = cy - inner + int(np.median(run))
                    outer.append((x + dx * r, row) if dx else (row, y + dy * r))
        if len(outer) == 3:
            yield part("transistor", [x - r, y - r, x + r, y + r], outer)
            continue
        for vertical in (False, True):
            mask, cx, cy = (ink.T, y, x) if vertical else (ink, x, y)
            if min(cx, mask.shape[1] - cx) <= r + 15:
                continue
            leads = []
            for sign in (-1, 1):
                strip = mask[cy - inner : cy + inner, cx + sign * np.arange(r + 5, r + 15)]
                if strip.any(axis=0).sum() < 8:
                    break
                row = int(np.median(np.nonzero(strip)[0])) + cy - inner
                leads.append((row, cx + sign * r) if vertical else (cx + sign * r, row))
            if len(leads) == 2:
                yield part("source candidate", [x - r, y - r, x + r, y + r], leads)
                break


def detect_shapes(ink):
    contours, _ = cv2.findContours(ink, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    if len(contours) > 5000:
        raise ValueError("Crop the image to one clearly visible circuit.")
    candidates = list(contact_shapes(contours, ink))
    candidates.extend(source_circles(ink))
    for contour in contours:
        if len(contour) < 3:
            continue
        candidates.extend(radial_shapes(contour, ink))
        if len(contour) >= 7:
            candidates.extend(oscillating_edges(contour))
    try:
        for kind, (x, y, w, h) in locate_symbols(255 - ink * 255, 144):
            cx, cy = x + w // 2, y + h // 2
            pair = (
                [(x, cy), (x + w - 1, cy)] if (w > h) == (kind == "R") else [(cx, y), (cx, y + h - 1)]
            )
            candidates.append(
                part({"R": "resistor", "C": "capacitor"}[kind], [x, y, x + w - 1, y + h - 1], pair)
            )
    except ValueError:
        pass
    candidates.extend(inline_symbols(ink))
    if len(candidates) > 800:
        raise ValueError("Too many symbol candidates. Crop the drawing.")
    accepted = []

    def size(shape):
        x, y, u, v = shape["box"]
        return max(u - x, v - y)

    for shape in sorted(candidates, key=size, reverse=True):
        x, y = center(shape["box"])
        if not any(
            hypot(x - center(a["box"])[0], y - center(a["box"])[1]) < size(a) * 0.44 for a in accepted
        ):
            if shape["kind"] == "resistor":
                fit_resistor(shape, ink)
                detect_wiper(shape, ink)
            accepted.append(shape)
    return accepted


def has_dot(ink, x, y):
    block = ink[max(0, y - 4) : y + 5, max(0, x - 4) : x + 5]
    if block.shape != (9, 9):
        return False
    # A dot must extend into all four quadrants beyond the wire thickness.
    return all(
        corner.sum() >= 3 for corner in (block[:3, :3], block[:3, -3:], block[-3:, :3], block[-3:, -3:])
    )


def ground_symbols(ink):
    """Look for three centered bars of decreasing width below a vertical stem."""
    strips = runs(ink, 5)
    if len(strips) > 800:
        return []
    result = []
    for x, u, y in strips:
        mid = (x + u) // 2
        if not 12 <= u - x <= 70 or y < 10:
            continue
        if not ink[y - 10 : y, mid - 1 : mid + 2].any(axis=1).all():
            continue
        rows = sorted(
            (b, c - a)
            for a, c, b in strips
            if abs((a + c) / 2 - mid) <= 2 and 2 <= b - y <= u - x and c - a < u - x
        )
        if len(rows) >= 2:
            (b, w), (d, r) = rows[:2]
            if 3 <= b - y <= 16 and abs((d - b) - (b - y)) <= 2 and r + 2 <= w <= u - x - 2:
                result.append({"label": "ground symbol", "point": [mid, y], "box": [x, y, u, d]})
    return result


def fit_contacts(parts, segments, ink):
    """Register edges of hollow contacts and triangle outlines at visible wire ends."""
    for item in parts:
        if item["kind"] not in (
            "selector",
            "switch",
            "connector",
            "op-amp",
            "diode",
            "transistor",
            "source candidate",
        ):
            continue
        radius = 9 if item["kind"] in ("selector", "switch") else 6
        for pin in item.get("pins", []):
            x, y = pin["point"]
            choices = []
            for line in segments:
                for a, b in (line[:2], line[2:]):
                    distance = hypot(a - x, b - y)
                    if distance > radius:
                        continue
                    # The contact center may be hollow. Require ink at its rim.
                    if not ink[max(0, b - 1) : b + 2, max(0, a - 1) : a + 2].any():
                        continue
                    choices.append((distance, a, b))
            if choices:
                _, a, b = min(choices)
                pin["point"] = [a, b]


def sketch_geometry(ink):
    shapes = sketch_shapes(ink, detect_shapes(ink))
    if not shapes:
        return None
    graph = sketch_graph(ink, shapes)
    if not graph or not any(p["net"] for s in shapes for p in s["pins"]):
        return None
    return {"components": shapes, **graph}


def graph_signature(graph):
    """Compare complete two-terminal networks independently of wire numbering."""
    nets = defaultdict(list)
    parts = sorted(graph["components"], key=lambda s: center(s["box"]))
    if graph["possible_gaps"] or not any(s["kind"] == "source candidate" for s in parts):
        return None
    for index, shape in enumerate(parts):
        pins = {pin["net"] for pin in shape["pins"]}
        if len(pins) != 2 or None in pins or len(shape["pins"]) != 2:
            return None
        for net in pins:
            nets[net].append(index)
    if any(len(devices) < 2 for devices in nets.values()):
        return None
    return tuple(s["kind"] for s in parts), tuple(sorted(tuple(v) for v in nets.values()))


def restore_geometry(graph, inverse, shape):
    def point(x, y):
        a, b = np.rint(inverse @ [x, y, 1]).astype(int)
        return [int(a.clip(0, shape[1] - 1)), int(b.clip(0, shape[0] - 1))]

    for item in graph["components"]:
        item["box"] = restore_box(item["box"], inverse, shape)
        for pin in item["pins"]:
            pin["point"] = point(*pin["point"])
    for wire in graph["wires"]:
        x, y, u, v = wire["line"]
        wire["line"] = point(x, y) + point(u, v)
    for item in graph["contacts"]:
        item["point"] = point(*item["point"])


def try_level_geometry(image, original):
    """Retry ambiguous pen strokes around the dominant wire angle."""
    if original["possible_gaps"] or not 2 <= len(original["components"]) <= 16:
        return original
    tilt = wire_angle((wire["line"] for wire in original["wires"]), minimum=2.5, maximum=25, spread=7)
    initial = graph_signature(original)
    if tilt is None:
        if initial or not any(s["kind"] == "source candidate" for s in original["components"]):
            return original
        # Perspective can change the slopes of opposite edges in different directions.
        tilt = 0
    angle = round(tilt)
    votes = defaultdict(list)
    if initial:
        votes[initial].append(original)
    w, h = image.size
    for delta in (0, -2, 2, -4, 4, -6, 6, -8, 8):
        rotation = angle + delta
        if not rotation:
            continue
        transform = cv2.getRotationMatrix2D((w / 2, h / 2), rotation, 1)
        sample = cv2.warpAffine(np.asarray(image), transform, (w, h), borderMode=cv2.BORDER_REPLICATE)
        mask = paper_mask(Image.fromarray(sample))
        alt = sketch_geometry(mask) if mask is not None else None
        if not alt or alt["possible_gaps"] or len(alt["components"]) < len(original["components"]):
            continue
        restore_geometry(alt, cv2.invertAffineTransform(transform), (h, w))
        if any(s["box"][0] >= s["box"][2] or s["box"][1] >= s["box"][3] for s in alt["components"]):
            continue
        key = graph_signature(alt)
        if key:
            alt["geometry_rotation_deg"] = rotation
            votes[key].append(alt)
            if key == initial and len(votes[key]) >= 3:
                return original
    # Thin or faded strokes may disappear at the original resolution.
    # Use two different thresholds or scales and still require agreement.
    if not initial and max(map(len, votes.values()), default=0) < 2:
        for factor, scale in ((0.85, 1), (0.95, 1), (1.05, 1.2), (1.05, 1.3)):
            if max(w, h) * scale > 1200:
                continue
            sample = image if scale == 1 else image.resize((round(w * scale), round(h * scale)))
            mask = paper_mask(sample, contrast_factor=factor)
            alt = sketch_geometry(mask) if mask is not None else None
            if not alt or len(alt["components"]) < len(original["components"]):
                continue
            if scale != 1:
                inverse = np.array([[w / sample.width, 0, 0], [0, h / sample.height, 0]])
                restore_geometry(alt, inverse, (h, w))
            key = graph_signature(alt)
            if key:
                alt.update(geometry_contrast_factor=factor, geometry_scale=scale)
                votes[key].append(alt)
                if len(votes[key]) >= 2:
                    break
    if not votes:
        return original
    best = max(votes, key=lambda key: (len(votes[key]), len(key[0])))
    # Do not replace the original evidence based on one rotation alone.
    return votes[best][0] if len(votes[best]) >= 2 else original


def sketch_report(ink, ocr, image=None):
    graph = sketch_geometry(ink)
    if not graph:
        return None
    if image is not None:
        graph = try_level_geometry(image, graph)
    shapes = graph.pop("components")
    segments = [w["line"] for w in graph["wires"]]
    if ocr:
        from circuit2dsp.sketch_readings import suggest_readings

        suggest_readings(ink, shapes, wire_angle(segments))
    words = read_words(ink, shapes, segments, correct_angle=True) if ocr else []
    parts, rails = labels([word for word in words if not word.get("conflict")])
    rails.extend(ground_symbols(ink))
    associate(parts, shapes)
    return {"mode": "pen strokes", "components": parts, "ports": rails, "readings": words, **graph}


def ink_only_sketch(image):
    """Route a high-contrast scan only with an enclosed source mark and two leads."""
    from circuit2dsp.sketch_readings import source_symbol

    if min(image.size) < 100:
        return None
    gray = np.asarray(image.convert("L"))
    if np.mean((gray > 12) & (gray < 243)) >= 0.05:
        return None
    _, mask = cv2.threshold(gray, 0, 1, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)
    if not 0.001 < mask.mean() < 0.12:
        return None
    contours, _ = cv2.findContours(mask, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    if len(contours) <= 3500 and any(source_symbol(mask, s) for s in ellipses(contours, mask)):
        return mask


def raster_report(image, *, ocr=True):
    paper = paper_mask(image)
    if paper is not None:
        report = sketch_report(paper, ocr, image)
        if report:
            return report
    else:
        mask = ink_only_sketch(image)
        if mask is not None:
            report = sketch_report(mask, ocr)
            if report and any(
                p["kind"] in ("resistor", "capacitor", "inductor") and p.get("shape")
                for p in report["components"]
            ):
                return report
    ink = binarize(image)
    if ink.mean() > 0.32:
        raise ValueError("Too much background detail. Crop to a schematic on plain paper.")
    shapes = detect_shapes(ink)
    wires = ink.copy()
    for symbol in shapes:
        x, y, u, v = symbol["box"]
        if symbol["kind"] in ("op-amp", "diode", "transistor", "source candidate"):
            x, y, u, v = x - 3, y - 3, u + 3, v + 3
        if symbol["kind"] in ("switch", "selector"):
            # Retain the connection up to each contact, excluding the blade.
            pins = symbol["pins"]
            a, b = pins[0]["point"]
            c, d = pins[1]["point"]
            if abs(c - a) > abs(d - b):
                x, u = sorted([a, c])
            else:
                y, v = sorted([b, d])
        wires[max(0, y) : v + 1, max(0, x) : u + 1] = 0
    segments = [[x, y, u, y] for x, u, y in runs(wires, 15)]
    segments.extend([x, y, x, v] for y, v, x in runs(wires.T, 15))
    if len(segments) > 1800:
        raise ValueError("Too many strokes. Crop to one schematic.")
    fit_contacts(shapes, segments, ink)
    words = read_words(ink, shapes, segments) if ocr else []
    parts, rails = labels([word for word in words if not word.get("conflict")])
    rails.extend(ground_symbols(ink))
    associate(parts, shapes)
    graph = trace_wires(segments, parts, lambda x, y: has_dot(ink, x, y), tolerance=1, gap_limit=12)
    return {"mode": "raster", "components": parts, "ports": rails, "readings": words, **graph}
