"""Fit small printed component labels on the source grid before preview sharpening."""

from functools import lru_cache

import numpy as np

from .small_print import alphabet


@lru_cache(maxsize=1)
def templates():
    chars = "RC0123456789kmunp."
    rows = [item for phase in (0, 0.25, 0.5, 0.75) for item in alphabet(phase)]
    return (
        chars,
        np.array([size for size, _ in rows]),
        np.array([[glyphs[c] for c in chars] for _, glyphs in rows]),
    )


def weights(x):
    # Lanczos footprint in native pixels, including fractional sample phases.
    w = np.where(abs(x) < 3, np.sinc(x) * np.sinc(x / 3), 0.0)
    return w / w.sum(axis=1, keepdims=True)


def fit(native, scale, box, kind):
    """Beam-search a complete label. Compare competing words across all origins."""
    x, y, right, bottom = box
    if not (4 <= bottom - y <= 8 and 5 <= right - x <= 36):
        return []
    sx, sy = scale
    if native.mode != "L" or not all(0.60 <= ratio <= 0.75 for ratio in scale):
        return []
    a, b, c, d = (
        round(x * sx) - 1,
        round(y * sy) - 1,
        round(right * sx) + 1,
        round(bottom * sy) + 1,
    )
    if a < 0 or b < 0 or c > native.width or d > native.height:
        return []
    ink = 255.0 - np.asarray(native.crop((a, b, c, d)))
    # Subtract the continuous stroke of a neighboring vertical wire.
    ink -= np.min(ink, axis=0)
    energy = np.sum(ink**2)
    if not energy:
        return []
    chars, sizes, glyphs = templates()
    # Project a glyph at each possible baseline and advance onto the same
    # sample grid as the input. Only the first step needs all origins.
    left = x - 3
    xx = np.arange(left - 8, right + 20)
    yy = np.arange(bottom - 18, bottom + 14)
    wx = weights((xx[None, :] + 0.5) * sx - np.arange(a, c)[:, None] - 0.5)
    wy = weights((yy[None, :] + 0.5) * sy - np.arange(b, d)[:, None] - 0.5)
    h = np.lib.stride_tricks.sliding_window_view(wx, 12, axis=1).transpose(1, 2, 0)[8:]
    v = np.lib.stride_tricks.sliding_window_view(wy, 12, axis=1).transpose(1, 0, 2)[
        8:13
    ]
    font, line, start = np.indices((len(sizes), 5, 5)).reshape(3, -1)
    pos = start.astype(float)
    images = np.zeros((len(pos), *ink.shape))
    words = [""] * len(pos)
    scores = {}
    for i in range(7):
        choices = kind if kind and i == 0 else "0123456789"
        if not kind and i:
            choices += "kmunp."
        ids = [chars.index(ch) for ch in choices]
        step = np.array(
            [
                {"C": 0.722, "R": 0.722, "k": 0.5, "m": 0.833, ".": 0.278}.get(
                    ch, 0.556
                )
                for ch in choices
            ]
        )
        advance = pos[:, None] + sizes[font, None] * step
        blocks = (
            v[line, None]
            @ glyphs[font[:, None], ids]
            @ h[np.rint(pos).astype(int), None]
        )
        rendered = images[:, None] + blocks
        delta = (ink - rendered) ** 2
        if i:
            final = np.abs(advance + left - right) <= 2
            if not kind:
                final[:, :10] = False
                final[:, -1] = False
            for j, k in zip(*np.nonzero(final)):
                if words[j].endswith("."):
                    continue
                token = words[j] + choices[k]
                score = delta[j, k].sum() / energy
                scores[token] = min(score, scores.get(token, 1.0))
        # Do not prune a digit based on the unknown right-hand neighbour.
        partial = np.sum(
            delta.sum(axis=2)
            * (np.arange(a, c) + 0.5 < (advance[:, :, None] + left) * sx),
            axis=2,
        )
        valid = advance + left < right - 1
        if not kind and i:
            valid[:, 10:-1] = False
            valid[:, -1] &= np.array(["." not in s for s in words])
        j, k = np.nonzero(valid)
        if not len(j):
            break
        keep = np.argsort(partial[j, k])[:160]
        j, k = j[keep], k[keep]
        images, pos, font, line = rendered[j, k], advance[j, k], font[j], line[j]
        words = [words[r] + choices[t] for r, t in zip(j, k)]
    return sorted(scores.items(), key=lambda row: row[1])[:4]
