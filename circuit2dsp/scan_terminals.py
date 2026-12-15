"""Geometric terminal candidates for right-facing op-amps on schematic scans."""
import numpy as np


def find_opamp_terminals(image):
    import cv2

    rgb = np.asarray(image.convert("RGB"))
    scale = min(1, 1100 / max(rgb.shape[:2]))
    if scale < 1:
        rgb = cv2.resize(rgb, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    height, width = rgb.shape[:2]
    if min(height, width) < 26:
        return []
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    ink = gray < 220
    red, green, blue = np.moveaxis(rgb.astype(np.int16), 2, 0)
    colored = (red - green > 22) & (red - blue > 22)
    symbol_ink = colored if np.count_nonzero(colored) > 80 else ink
    distance = cv2.distanceTransform((~symbol_ink).astype(np.uint8), cv2.DIST_L2, 3)
    closeness = np.maximum(0, 1 - distance / 2.8).astype(np.float32)
    neighborhood = np.ones((9, 9), np.uint8)
    hits = []
    for span in range(24, min(width - 1, int(height / 0.866), 92), 2):
        upright = round(span * 0.866)
        kernel = np.zeros((upright + 1, span + 1), np.float32)
        outline = np.array([[0, 0], [span, upright // 2], [0, upright]], np.int32)
        cv2.polylines(kernel, [outline], True, 1.0, 1)
        score = cv2.matchTemplate(closeness, kernel, cv2.TM_CCORR) / kernel.sum()
        maxima = (score >= 0.90) & (score == cv2.dilate(score, neighborhood))
        for y, x in np.argwhere(maxima):
            hits.append((float(score[y, x]), int(x), int(y), span, upright))

    accepted = []
    for confidence, x, y, span, upright in sorted(hits, reverse=True):
        if any(abs(x - left) < max(span, other_span) / 2
               and abs(y - top) < max(upright, other_height) / 2
               for _, left, top, other_span, other_height in accepted):
            continue
        accepted.append((confidence, x, y, span, upright))

    symbols = []
    for confidence, x, y, span, upright in sorted(accepted, key=lambda item: (item[2], item[1])):
        terminals = {}
        if x >= 5 and x + span + 5 < width:
            for name, center in (("upper", y + upright * 0.19), ("lower", y + upright * 0.81)):
                rows = np.arange(round(center - 0.13 * upright), round(center + 0.13 * upright) + 1)
                coverage = ink[rows, x - 5:x].sum(axis=1)
                best = coverage.max()
                if best >= 3:
                    row = min(rows[coverage == best], key=lambda row: abs(row - center))
                    terminals[name] = [x / width, int(row) / height]
            tip_x = x + span
            tip_y = y + upright // 2
            outgoing = ink[tip_y - 2:tip_y + 3, tip_x + 1:tip_x + 5]
            if outgoing.any(axis=0).sum() >= 3:
                terminals["output"] = [tip_x / width, tip_y / height]
        symbols.append({
            "bounds": [x / width, y / height, (x + span) / width, (y + upright) / height],
            "shape_score": round(confidence, 4),
            "terminals": terminals,
        })
    return symbols
