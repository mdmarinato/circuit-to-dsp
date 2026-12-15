"""Locate orthogonal IEC resistor bodies and parallel-plate capacitor bodies."""

from itertools import combinations

import cv2
import numpy as np


def horizontal_bodies(ink, dpi):
    """Return horizontal resistors and capacitors with horizontal plates."""
    unit = dpi / 72
    kernel = np.ones((1, max(3, round(7 * unit)) | 1), np.uint8)
    horizontal = cv2.morphologyEx(ink, cv2.MORPH_OPEN, kernel)
    _, _, stats, _ = cv2.connectedComponentsWithStats(horizontal, connectivity=8)
    lines = [(int(x), int(y), int(w), int(h)) for x, y, w, h, _ in stats[1:]
             if 7 * unit <= w <= 45 * unit and h <= 2.5 * unit]
    if len(lines) > 800:
        raise ValueError("Crop the drawing to a single filter before checking symbols.")
    for first, second in combinations(lines, 2):
        (x1, y1, w1, h1), (x2, y2, w2, h2) = sorted((first, second), key=lambda line: line[1])
        gap = y2 + h2 / 2 - y1 - h1 / 2
        if not 2 * unit <= gap <= 16 * unit:
            continue
        tolerance = max(1, round(unit))
        if max(abs(x1 - x2), abs(x1 + w1 - x2 - w2)) > tolerance:
            continue
        left, right = min(x1, x2), max(x1 + w1, x2 + w2)
        interior = ink[y1 + h1:y2, left:right]
        if not interior.size:
            continue
        side = min(tolerance + 1, interior.shape[1] // 3)
        left_side = np.mean(np.any(interior[:, :side], axis=1))
        right_side = np.mean(np.any(interior[:, -side:], axis=1))
        ratio = (right - left) / gap
        quarter = interior.shape[1] // 4
        center_ink = interior[:, quarter:interior.shape[1] - quarter]
        middle = (left + right) // 2
        reach = max(1, round(3 * unit))
        if ratio >= 1.5 and min(left_side, right_side) >= 0.75:
            # Leads should enter the middle of the two short sides.
            center_y = (y1 + y2 + h2) // 2
            if not (np.any(ink[center_y - side:center_y + side + 1, max(0, left - reach):left])
                    and np.any(ink[center_y - side:center_y + side + 1, right:right + reach])):
                continue
            kind = "R"
        elif 1.3 <= ratio <= 5 and min(left_side, right_side) <= 0.2 and np.mean(center_ink) <= 0.15:
            # At least one plate must have a lead. One may be disconnected.
            top_lead = ink[max(0, y1 - reach):y1, middle - reach:middle + reach + 1]
            bottom_lead = ink[y2 + h2:y2 + h2 + reach, middle - reach:middle + reach + 1]
            if not (top_lead.any() or bottom_lead.any()):
                continue
            kind = "C"
        else:
            continue
        yield kind, (left, y1, right - left, y2 + h2 - y1)


def locate_symbols(image, dpi):
    ink = (image < 180).astype(np.uint8)
    result = list(horizontal_bodies(ink, dpi))
    result.extend((kind, (y, x, height, width))
                  for kind, (x, y, width, height) in horizontal_bodies(ink.T.copy(), dpi))
    return sorted(set(result))
