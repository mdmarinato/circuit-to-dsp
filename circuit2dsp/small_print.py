"""Conservative second reader for tiny, horizontal reference/value pairs."""

from functools import lru_cache
from io import BytesIO

import numpy as np
import pdfplumber


@lru_cache(maxsize=4)
def alphabet(phase=0):
    """Render fresh Type 1 glyphs. No source images or component values are stored."""
    chars = "RC0123456789kmunp."
    sizes = [i / 5 for i in range(30, 51)]
    stream = "".join(
        f"BT /F {size} Tf {16 * j + 2 + phase} {16 * i + 4} Td ({ch}) Tj ET\n"
        for i, size in enumerate(sizes)
        for j, ch in enumerate(chars)
    )
    w, h = 16 * len(chars), 16 * len(sizes)
    pdf = (
        "%PDF-1.4\n1 0 obj << /Type/Catalog /Pages 2 0 R >> endobj\n"
        "2 0 obj << /Type/Pages /Kids [3 0 R] /Count 1 >> endobj\n"
        f"3 0 obj << /Type/Page /MediaBox [0 0 {w} {h}] /Parent 2 0 R "
        "/Resources << /Font << /F 4 0 R >> >> /Contents 5 0 R >> endobj\n"
        "4 0 obj << /Type/Font /Subtype/Type1 /BaseFont/Helvetica >> endobj\n"
        f"5 0 obj << /Length {len(stream)} >> stream\n{stream}endstream\nendobj\n"
        "trailer << /Root 1 0 R >>\n%%EOF"
    )
    with pdfplumber.open(BytesIO(pdf.encode())) as doc:
        image = doc.pages[0].to_image(resolution=72, antialias=True).original
    ink = 255 - np.asarray(image.convert("L"), dtype=float)
    return [
        (
            size,
            {
                ch: ink[h - 16 * i - 12 : h - 16 * i, 16 * j + 2 : 16 * j + 14]
                for j, ch in enumerate(chars)
            },
        )
        for i, size in enumerate(sizes)
    ]


def decode(ink, kind, patch=None):
    """Fit whole strings, retaining alternative digits, units and decimal points."""
    scores = {}
    width = ink.shape[1]
    # Four subpixel offsets reduce bias toward wide, dark glyphs. Score
    # alternatives across all offsets before accepting a single reading.
    templates = (row for phase in (0, 0.25, 0.5, 0.75) for row in alphabet(phase))
    for size, glyphs in templates:
        if abs(ink.shape[0] - 0.7 * size) > 1:
            continue
        padded = np.pad(ink, ((8 - ink.shape[0], 4), (3, 12)))
        if patch is not None and ink.shape[0] < 8:
            # Faint antialiasing outside the segmented body belongs to the
            # same glyph. Preserve it when fitting the complete text line.
            padded[7 - ink.shape[0] : 9, 2 : width + 4] = patch
        for start in range(1, 5):
            beam = [(0, "", start, np.zeros_like(padded))]
            for _ in range(7):
                candidates = []
                for _, text, pos, image in beam:
                    x = round(pos)
                    if x >= width + 3:
                        continue
                    symbols = kind if kind and not text else "0123456789"
                    if not kind and text and text[-1].isdigit():
                        symbols += "kmunp" + ("" if "." in text else ".")
                    for ch in symbols:
                        trial = image.copy()
                        trial[:, x : x + 12] = np.maximum(trial[:, x : x + 12], glyphs[ch])
                        step = {"C": 0.722, "R": 0.722, "k": 0.5, "m": 0.833, ".": 0.278}.get(
                            ch, 0.556
                        )
                        end = pos + size * step
                        word = text + ch
                        if (kind and len(word) > 1 or ch in "kmunp") and abs(width + 3 - end) <= 2:
                            error = ((padded - trial) ** 2).sum() / max(1, (padded**2).sum())
                            scores[word] = min(error, scores.get(word, 1))
                        if ch not in "kmunp" and end < width + 3:
                            error = ((padded[:, : round(end)] - trial[:, : round(end)]) ** 2).sum()
                            candidates.append((error, word, end, trial))
                beam = sorted(candidates, key=lambda item: item[0])[:4]
    return sorted(scores.items(), key=lambda item: item[1])[:3]


def tiny_pairs(image, components, *, native=None):
    """Read nearby pairs only when both fields are distinctive and uniquely owned."""
    try:
        import cv2
    except ImportError:
        return
    pixels = 255 - np.asarray(image.convert("L"))
    for part in components[:8]:
        x, y, u, v = map(int, part["box"])
        if max(u - x, v - y) > 60 or part["kind"] not in ("R", "C"):
            continue
        left, top = max(0, x - 42), max(0, y - 35)
        area = pixels[top : v + 35, left : u + 65]
        mask = (area > 65).astype("uint8")
        if native is not None:
            # Isolate letters touching a long wire in the text mask only.
            mask -= cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((11, 1), dtype=np.uint8))
            mask -= cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((1, 20), dtype=np.uint8))
        stats = cv2.connectedComponentsWithStats(mask)[2][1:]
        if len(stats) > 120:
            continue
        boxes = []
        for a, b, w, h, _ in sorted(stats.tolist()):
            if 3 <= h <= 8 and w < 45:
                for box in boxes:
                    if abs(box[2] - a) <= 2 and abs(box[3] - b - h) <= 1:
                        box[1:] = [min(box[1], b), a + w, max(box[3], b + h)]
                        break
                else:
                    boxes.append([a, b, a + w, b + h])
        pairs = [
            (ref, value)
            for ref in boxes
            for value in boxes
            if 5 <= ref[2] - ref[0] <= 25
            and 4 <= ref[3] - ref[1] <= 8
            and 3 <= value[0] - ref[2] <= 14
            and abs(value[3] - ref[3]) <= int(native is not None)
            and 4 <= value[3] - value[1] <= 8
            and value[2] - value[0] >= 6
            and x - 15 <= left + ref[0] <= u + 15
            and y - 25 <= top + ref[3] <= v + 25
        ]
        if len(pairs) != 1:
            continue
        # An isolated leading digit or decimal may have been discarded as a
        # small connected component. Test the original ink, before wire removal.
        ref, value = pairs[0]
        gutter = area[min(ref[1], value[1]):max(ref[3], value[3]), ref[2]:value[0]]
        if (gutter > 65).any():
            continue
        results = {}
        for field, (a, b, c, d) in zip(("id", "value"), pairs[0]):
            if min(a, b, area.shape[1] - c, area.shape[0] - d) < 1:
                break
            kind = part["kind"] if field == "id" else ""
            box = [left + a, top + b, left + c, top + d]
            if native is None:
                patch = area[b - 1 : d + 1, a - 1 : c + 1].astype(float)
                options = decode(patch[1:-1, 1:-1], kind, patch)
            else:
                from .sampled_print import fit
                scale = (native.width / image.width, native.height / image.height)
                options = fit(native, scale, box, kind)
            if len(options) < 2:
                break
            word, error = options[0]
            gap = options[1][1] - error
            if error > 0.065 or gap < (0.014 if native is not None else 0.022) or options[1][1] < 1.4 * error:
                break
            evidence = part["fields"][field]
            if evidence["candidate"] not in (None, word):
                break
            results[field] = {
                "box": box,
                "raw": word,
                "pass": "sampled_print" if native is not None else "small_print",
                "margin": round(float(gap), 5),
                "candidate": word,
                "error": round(float(error), 5),
            }
        if len(results) == 2:
            for field, result in results.items():
                evidence = part["fields"][field]
                evidence["readings"].append(result)
                evidence["candidate"] = result["candidate"]
