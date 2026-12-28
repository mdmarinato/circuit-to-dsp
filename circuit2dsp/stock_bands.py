"""Suggest values for one centered, horizontal resistor under neutral light."""

from colorsys import rgb_to_hsv
from decimal import Decimal

import numpy as np
from PIL import Image, ImageFilter


DIGITS = "black brown red orange yellow green blue violet gray white".split()
POWERS = {name: i for i, name in enumerate(DIGITS)} | {"gold": -1, "silver": -2}
TOLERANCE = {"brown", "red", "green", "blue", "violet", "gray", "gold", "silver"}


def _color(rgb):
    hue, saturation, brightness = rgb_to_hsv(*(rgb / 255))
    hue *= 360
    if brightness < .20:
        return "black"
    if saturation < .20:
        if brightness > .87:
            return "white"
        return "silver" if brightness > .65 else "gray"
    if hue < 10 or hue >= 345:
        return "brown" if brightness < .72 and saturation < .90 else "red"
    if hue < 43:
        if brightness < .65:
            return "brown"
        return "orange" if saturation > .78 else "gold"
    if hue < 70:
        return "gold" if brightness < .91 or saturation < .78 or hue < 53 else "yellow"
    if hue < 170:
        return "green"
    if hue < 255:
        return "blue"
    return "violet"


def _bands(image):
    # Sample a thin central belt to avoid curved edges, shadows and leads.
    image = image.copy()
    image.thumbnail((960, 480), Image.Resampling.LANCZOS)
    w, h = image.size
    if w < 60 or h < 12 or w < h:
        return []
    belt = image.crop((0, 2*h//5, w, 3*h//5)).filter(ImageFilter.MedianFilter(3))
    pixels = np.asarray(belt, dtype=np.int16)
    profile = np.median(pixels, axis=0)
    middle = profile[w//5:4*w//5]
    # The paint between bands should be the most common central color.
    samples = middle[::max(1, len(middle)//32)]
    distances = np.max(np.abs(middle[:, None] - samples), axis=2)
    body = samples[np.argmax((distances < 36).sum(axis=0))]
    stripe = np.max(np.abs(profile - body), axis=1) >= 36
    edges = np.flatnonzero(np.diff(np.r_[False, stripe, False]))
    runs = [(a, b) for a, b in edges.reshape(-1, 2)
            if a > 0 and b < w and b - a >= max(2, w//80)]
    if len(runs) not in (4, 5):
        return []
    widths = [b - a for a, b in runs]
    if max(widths) > min(3 * min(widths), w / 6) or runs[-1][1] - runs[0][0] < w / 4:
        return []
    colors = []
    for a, b in runs:
        center = (a + b) // 2
        rgb = np.median(profile[a:b], axis=0)
        if np.mean(np.max(np.abs(pixels[:, center] - rgb), axis=1) < 48) < .7:
            return []
        colors.append(_color(rgb))
    return colors


def read_bands(image):
    """Return all plausible reading directions. The caller must request review."""
    colors = _bands(image)
    if not colors:
        return []
    suggestions = []
    for row, direction in ((colors, "left to right"), (colors[::-1], "right to left")):
        digits, multiplier, tolerance = row[:-2], row[-2], row[-1]
        if tolerance not in TOLERANCE or digits[0] == "black" or any(c not in DIGITS for c in digits):
            continue
        number = Decimal("".join(str(DIGITS.index(c)) for c in digits))
        value = format(number.scaleb(POWERS[multiplier]), "f")
        suggestions.append({"kind": "R", "value": value, "evidence": f"{' '.join(row)} ({direction})"})
    return suggestions
