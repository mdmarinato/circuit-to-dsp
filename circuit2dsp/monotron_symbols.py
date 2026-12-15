"""Resolve the 2SK433 and PT2399 drawing conventions on the pinned Korg page."""

from math import hypot

from circuit2dsp.inspection_labels import center
from circuit2dsp.circuit_graph import DEVICE_PINS

MONOTRON = "ce0d8d050366265ff3b909af76357342763815105aacfebd1146abd0c52020ae"


def only(items, label):
    if len(items) != 1:
        raise ValueError(f"Expected one {label} on the reviewed Korg page.")
    return items[0]


def recover_jfets(words, circles, segments):
    """Separate internal channel strokes from the external D, G and S leads."""
    parts = []
    for ref in ("F1", "F2", "F3"):
        box = only([w["box"] for w in words if w["text"] == ref], ref)
        x, y, _, _ = box
        model = only(
            [
                w
                for w in words
                if w["text"] == "2SK433" and abs(w["box"][0] - x) < 0.2 and 0 < w["box"][1] - y < 9
            ],
            f"{ref} model",
        )
        body = only(
            [c for c in circles if hypot(center(c)[0] - x, center(c)[1] - y) < 15], f"{ref} body"
        )
        cx, cy = center(body)
        radius = (body[2] - body[0]) / 2
        # The left channel bar intersects a short horizontal line drawing
        # the transistor channel. Neither stroke represents an external wire.
        bar = only(
            [
                s
                for s in segments
                if s[0] == s[2]
                and cx - radius < s[0] < cx
                and cy - radius < s[1] < cy < s[3] < cy + radius
            ],
            f"{ref} channel bar",
        )
        link = only(
            [
                s
                for s in segments
                if s[1] == s[3] and s[0] == bar[0] and cy < s[1] < bar[3] and cx < s[2] < cx + radius
            ],
            f"{ref} internal link",
        )
        gate = link[:2]
        channel = link[2]
        # Both vertical contacts extend out of the circle on the right.
        leads = [s for s in segments if s[0] == s[2] == channel]
        drain = only([s[2:] for s in leads if cy - 1.5 * radius < s[3] < cy - radius], f"{ref} drain")
        source = only([s[:2] for s in leads if cy + radius < s[1] < cy + 1.5 * radius], f"{ref} source")
        segments.remove(bar)
        segments.remove(link)
        circles.remove(body)
        pins = [
            {"point": pt, "role": role}
            for pt, role in zip((drain, gate, source), DEVICE_PINS["j"], strict=True)
        ]
        parts.append(
            dict(
                id=ref,
                kind="JFET",
                shape=True,
                label_box=box,
                box=body,
                pins=pins,
                text=model["text"],
                value_box=model["box"],
            )
        )
    return parts


def attach_delay(parts, rectangles, segments):
    """Number the eight leads on each side in the orientation of this sheet."""
    chip = only([p for p in parts if p.get("id") == "IC5" and p.get("text") == "PT2399"], "IC5")
    x, y, _, _ = chip["label_box"]
    body = only(
        [
            box
            for box in rectangles
            if abs(box[0] - x) < 0.2 and 0 < y - box[3] < 2 and box[3] - box[1] > 40
        ],
        "PT2399 package",
    )
    left, top, right, bottom = body
    pins = []
    for edge, reverse in ((left, False), (right, True)):
        rows = sorted(
            [
                a
                for x, a, u, b in segments
                if a == b and top < a < bottom and abs((x if reverse else u) - edge) < 0.1
            ],
            reverse=reverse,
        )
        if len(rows) != 8 or any(
            abs(row - (top + (i + 0.5) * (bottom - top) / 8)) > 0.1
            for i, row in enumerate(sorted(rows))
        ):
            raise ValueError("Check the spacing of all 16 PT2399 pins.")
        pins.extend({"point": [edge, row], "role": str(n)} for n, row in enumerate(rows, len(pins) + 1))
    chip.update(box=body, pins=pins, shape=True)
