"""Trace sloping pen strokes in photographs. Coordinates stay in the original page frame."""

from collections import defaultdict
from itertools import combinations
from math import hypot

import cv2
import numpy as np

from circuit2dsp.inspection_labels import center
from circuit2dsp.inspection_vector import part
from circuit2dsp.sketch_wires import paths
from circuit2dsp.sketch_readings import source_symbol


def paper_mask(image, contrast_factor=1.05):
    """Estimate paper separately in each channel to retain coloured ink on coloured paper."""
    if min(image.size) < 100:
        return None
    rgb = np.asarray(image.convert("RGB"))
    sample = rgb[::4, ::4]
    if np.mean((sample > 12) & (sample < 243)) < 0.05:
        return None
    smooth = cv2.GaussianBlur(rgb, (5, 5), 1)
    paper = cv2.morphologyEx(smooth, cv2.MORPH_CLOSE, np.ones((19, 19), np.uint8))
    contrast = (paper - smooth).max(axis=2)
    threshold, _ = cv2.threshold(contrast, 0, 255, cv2.THRESH_OTSU)
    ink = (contrast > max(17, threshold * contrast_factor)).astype(np.uint8)
    if 0.001 < ink.mean() < 0.12:
        return ink
    return None


def bends(contour):
    """Find alternating turns between two longer leads in any orientation."""
    for epsilon in (3, 5):
        vertices = cv2.approxPolyDP(contour, epsilon, True).reshape(-1, 2)
        if not 6 <= len(vertices) <= 1400:
            continue
        steps = np.roll(vertices, -1, axis=0) - vertices
        lengths = np.linalg.norm(steps, axis=1)
        unit = steps / np.maximum(lengths, 1)[:, None]
        dx, dy = unit.T
        turns = dx * np.roll(dy, -1) - dy * np.roll(dx, -1)
        for start in np.flatnonzero(lengths >= 23):
            # Two pen strokes along the body axis bound the zigzag.
            indices = (start + np.arange(1, 16)) % len(vertices)
            for n in range(4, min(14, len(vertices) - 2)):
                end = indices[n]
                if lengths[end] < 20 or unit[start] @ unit[end] < 0.78:
                    continue
                chain = vertices[indices[: n + 1]]
                chord = chain[-1] - chain[0]
                span = np.linalg.norm(chord)
                if not 19 < span < 190 or chord @ unit[start] < span * 0.84:
                    continue
                if n == 4 and span > 55:
                    continue
                turns_here = turns[indices[: n - 1]]
                if (turns_here[1:] * turns_here[:-1] >= 0).any():
                    continue
                axis = chord / span
                across = (chain - chain[0]) @ [-axis[1], axis[0]]
                swings = abs(np.diff(across))
                if np.median(swings) < 6 or swings.min() < swings.max() * 0.18:
                    continue
                if not 1.1 < span / np.ptp(across) < 7.5:
                    continue
                yield part(
                    "resistor",
                    [*chain.min(0).tolist(), *chain.max(0).tolist()],
                    [chain[0].tolist(), chain[-1].tolist()],
                )
                break


def ellipses(contours, ink):
    """A source needs an enclosed mark and ink leaving two opposite sides."""
    for c in contours:
        x, y, w, h = cv2.boundingRect(c)
        if len(c) < 12 or min(w, h) < 36 or max(w, h) > 165 or not 0.55 < w / h < 1.8:
            continue
        if not 0.57 < abs(cv2.contourArea(c)) / (w * h) < 0.84:
            continue
        a, b = x + w // 2, y + h // 2
        if ink[b - h // 4 : b + h // 4, a - w // 4 : a + w // 4].sum() < min(w, h) // 3:
            continue
        for vertical in (True, False):
            mask, cx, cy, u, v = (ink.T, b, a, h, w) if vertical else (ink, a, b, w, h)
            if min(cx, mask.shape[1] - cx) <= u // 2 + 15:
                continue
            pins = []
            for direction in (-1, 1):
                edge = cx + direction * (u // 2 + 6)
                strip = mask[cy - v // 3 : cy + v // 3, edge + direction * np.arange(9)]
                if strip.any(axis=0).sum() < 8:
                    break
                row = cy - v // 3 + int(np.median(np.nonzero(strip)[0]))
                pins.append((row, edge) if vertical else (edge, row))
            if len(pins) == 2:
                yield part("source candidate", [x - 5, y - 5, x + w + 5, y + h + 5], pins)
                break


def sketch_shapes(ink, candidates):
    contours, _ = cv2.findContours(ink, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    # A continuous zigzag is stronger evidence than short skeleton spurs.
    # Preserve priority for real enclosed coil loops and opposed plates.
    forked = list(forks(ink))
    extra = list(ellipses(contours, ink)) + list(loop_rows(ink))
    extra.extend(s for s in forked if s["kind"] == "capacitor")
    for c in contours:
        if len(c) > 10 and max(cv2.boundingRect(c)[2:]) > 95:
            extra.extend(bends(c))
    extra.extend(s for s in forked if s["kind"] == "inductor")
    shapes = []
    _, groups, stats, _ = cv2.connectedComponentsWithStats(ink)
    span = np.max(stats[:, 2:4], axis=1)
    span[0] = 0
    # A nearby handwritten label can resemble a third lead. An enclosed
    # source mark with two opposed contacts takes priority over that guess.
    marked = [s for s in extra if s["kind"] == "source candidate" and source_symbol(ink, s)]
    priority = [s for s in candidates if len(s["pins"]) > 2]
    for s in [*marked, *priority, *extra, *candidates]:
        x, y, u, v = s["box"]
        if s["kind"] in ("resistor", "capacitor"):
            # A tiny zigzag or two strokes in a letter need an external lead.
            length = max(u - x, v - y)
            if (s["kind"] == "resistor" and length < 20) or (
                length < 45
                and span[groups[max(0, y) : v + 1, max(0, x) : u + 1]].max(initial=0) < length + 28
            ):
                continue
        a, b = center(s["box"])
        if any(
            hypot(a - center(t["box"])[0], b - center(t["box"])[1])
            < max(u - x, v - y, t["box"][2] - t["box"][0], t["box"][3] - t["box"][1]) * 0.45
            for t in shapes
        ):
            continue
        shapes.append(s)
        if len(shapes) > 250:
            raise ValueError("Too many pen strokes. Crop to one schematic.")
    return shapes


def forks(ink):
    """Two opposed T ends form plates. A row of short side loops suggests a coil."""

    strokes = paths(ink)
    if not strokes:
        return
    arms = defaultdict(list)
    for line in strokes:
        arms[line[0]].append(line)
        arms[line[-1]].append(line[::-1])
    plates = []
    chain = defaultdict(set)
    for point, branches in arms.items():
        if len(branches) != 3:
            continue
        tips = [line for line in branches if len(arms[line[-1]]) == 1 and 5 <= len(line) <= 45]
        if len(tips) == 2:
            first, second = [np.array(line[-1]) - point for line in tips]
            w, h = np.linalg.norm(first), np.linalg.norm(second)
            remaining = next(line for line in branches if line not in tips)
            if w + h >= 12 and first @ second < -0.68 * w * h and len(remaining) > 17:
                normal = np.array(remaining[14]) - point
                if not normal.any():
                    continue
                plates.append((point, normal / np.linalg.norm(normal), tips, w + h))
        if min(map(len, branches)) <= 18:
            for line in branches:
                end = line[-1]
                if 8 <= len(line) <= 30 and len(arms[end]) == 3 and min(map(len, arms[end])) <= 18:
                    chain[point].add(end)
    for (a, axis, tips, w), (b, other, ends, h) in combinations(plates[:150], 2):
        delta = np.subtract(b, a)
        length = np.linalg.norm(delta)
        if not 6 <= length <= min(38, w, h) or axis @ other > -0.8 or not 0.55 < w / h < 1.8:
            continue
        if delta @ axis > -0.75 * length or delta @ other < 0.75 * length:
            continue
        pts = np.array([line[-1] for line in tips + ends] + [a, b])
        yield part("capacitor", [*pts.min(0).tolist(), *pts.max(0).tolist()], [a, b])
    seen = set()
    for start in chain:
        if start in seen or len(chain[start]) != 1:
            continue
        row = [start]
        while row[-1] not in seen:
            seen.add(row[-1])
            choices = chain[row[-1]] - seen
            if len(choices) != 1:
                break
            row.append(next(iter(choices)))
        if not 3 <= len(row) <= 9:
            continue
        delta = np.subtract(row[-1], row[0])
        span = np.linalg.norm(delta)
        if span < 23 or span > 160:
            continue
        axis = delta / span
        normal = np.array([-axis[1], axis[0]])
        if np.ptp(np.array(row) @ normal) > 8 or (np.diff(np.array(row) @ axis) < 6).any():
            continue
        # Lobes must repeat on the same side of the lead.
        offsets = []
        for pt in row:
            sides = [line for line in arms[pt] if line[-1] not in row and len(line) <= 20]
            if sides:
                offsets.append(max((np.subtract(line[-1], pt) @ normal for line in sides), key=abs))
        if max(sum(v > 2 for v in offsets), sum(v < -2 for v in offsets)) < 3:
            continue
        low, high = np.min(row, axis=0) - 7, np.max(row, axis=0) + 7
        yield part(
            "inductor",
            [*low.clip(0).tolist(), *np.minimum(high, ink.shape[::-1]).tolist()],
            [row[0], row[-1]],
        )


def loop_rows(ink):
    """Look for a compact row of enclosed turns on a longer continuous stroke."""
    contours, tree = cv2.findContours(ink, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    holes = defaultdict(list)
    if tree is None:
        return
    for c, entry in zip(contours, tree[0]):
        parent = int(entry[-1])
        if parent < 0 or max(cv2.boundingRect(contours[parent])[2:]) < 150:
            continue
        x, y, w, h = cv2.boundingRect(c)
        if 3 <= min(w, h) and max(w, h) < 23:
            holes[parent].append((x + w // 2, y + h // 2))
    for points in holes.values():
        if not 3 <= len(points) <= 60:
            continue
        while points:
            row = [points.pop()]
            for x, y in row:
                for a, b in points.copy():
                    if hypot(x - a, y - b) < 26:
                        points.remove((a, b))
                        row.append((a, b))
            if not 3 <= len(row) <= 9:
                continue
            low, high = np.min(row, axis=0), np.max(row, axis=0)
            axis = int(np.argmax(high - low))
            if (high - low)[axis] < 30:
                continue
            row.sort(key=lambda p: p[axis])
            first, last = row[0], row[-1]
            dx, dy = np.subtract(last, first)
            if np.ptp(np.array(row) @ [-dy, dx]) > 8 * hypot(dx, dy):
                continue
            box = [*(low - 13).clip(0).tolist(), *np.minimum(high + 13, ink.shape[::-1]).tolist()]
            yield part("inductor", box, [first, last])


def wire_angle(segments, *, minimum=4, maximum=28, spread=4):
    """Weight long conductors by length and treat perpendicular axes alike."""
    slopes = []
    for x, y, u, v in segments:
        length = hypot(u - x, v - y)
        if length >= 42:
            angle = (np.degrees(np.arctan2(v - y, u - x)) + 45) % 90 - 45
            slopes.extend([angle] * round(length / 10))
    if len(slopes) < 20:
        return None
    angle = float(np.median(slopes))
    if not minimum <= abs(angle) <= maximum or np.median(abs(np.asarray(slopes) - angle)) > spread:
        return None
    return angle


def level_text(text, segments):
    """Use the dominant wire direction for OCR only, leaving the wire mask intact."""
    angle = wire_angle(segments)
    if angle is None:
        return text, None
    h, w = text.shape
    transform = cv2.getRotationMatrix2D((w / 2, h / 2), angle, 1)
    level = cv2.warpAffine(text, transform, (w, h), flags=cv2.INTER_NEAREST)
    if cv2.countNonZero(level) < 0.98 * cv2.countNonZero(text):
        return text, None
    return level, cv2.invertAffineTransform(transform)


def restore_box(box, inverse, shape):
    x, y, u, v = box
    corners = np.array([[x, y, 1], [x, v, 1], [u, y, 1], [u, v, 1]]) @ inverse.T
    lo = np.floor(corners.min(0)).astype(int).clip(0)
    hi = np.minimum(np.ceil(corners.max(0)).astype(int), shape[::-1])
    return [*lo.tolist(), *hi.tolist()]
