"""Identify component outlines and wire paths in vector PDF drawings."""

from itertools import pairwise
from math import hypot

from circuit2dsp.inspection_labels import (
    PREFIXES,
    REF,
    associate,
    center,
    labels,
    value_si,
)
from circuit2dsp.inspection_wires import trace_wires
from circuit2dsp.terminals import attach_terminals
from circuit2dsp.vector_kicad import (
    _component_properties,
    _paper_segment,
    _pin_contacts,
)
from circuit2dsp.vector_rc import KICAD_WIRE, filled_junction


def part(kind, box, points):
    return {"kind": kind, "shape": True, "box": list(box), "pins": [{"point": list(p)} for p in points]}


def zigzag(points):
    if not 7 <= len(points) <= 19:
        return False
    x, y = points[0]
    dx, dy = points[-1][0] - x, points[-1][1] - y
    length = hypot(dx, dy)
    if length < 5:
        return False
    along = [(u - x) * dx + (v - y) * dy for u, v in points]
    across = [((v - y) * dx - (u - x) * dy) / length for u, v in points[1:-1]]
    return (
        all(a < b for a, b in pairwise(along))
        and all(0.1 < abs(a) < length * 0.5 for a in across)
        and all(a * b < 0 for a, b in pairwise(across))
    )


def attach_packages(parts, boxes, segments):
    """Use a unique enclosed IC label and external leads on at least two sides."""
    candidates = {}
    for x, y, u, v in boxes:
        if not (12 <= u - x <= 240 and 12 <= v - y <= 240):
            continue
        owners = [
            i
            for i, item in enumerate(parts)
            if item["kind"] == "IC"
            and x < center(item["box"])[0] < u
            and y < center(item["box"])[1] < v
        ]
        if len(owners) != 1:
            continue
        leads = {}
        for a, b, c, d in segments:
            if b == d and y + 1 < b < v - 1:
                if abs(c - x) < 0.48 and a < x - 2:
                    leads[c, b] = "left"
                if abs(a - u) < 0.48 and c > u + 2:
                    leads[a, b] = "right"
            if a == c and x + 1 < a < u - 1:
                if abs(d - y) < 0.48 and b < y - 2:
                    leads[a, d] = "top"
                if abs(b - v) < 0.48 and d > v + 2:
                    leads[a, b] = "bottom"
        if 4 <= len(leads) <= 64 and len(set(leads.values())) >= 2:
            candidates.setdefault(owners[0], []).append(part("IC", [x, y, u, v], sorted(leads)))
    for i, choices in candidates.items():
        if len(choices) == 1:
            parts[i].update(choices[0])


def capacitor_pairs(rectangles):
    plates = []
    for r in rectangles:
        width, height = r["width"], r["height"]
        if 3 <= max(width, height) <= 50 and min(width, height) <= 0.22 * max(width, height):
            x, y = center(bounds(r))
            plates.append((width < height, x, y, max(width, height)))
    used = set()
    for i, (vertical, x, y, size) in enumerate(plates):
        if i in used:
            continue
        choices = []
        for j, (other, u, v, span) in enumerate(plates):
            if i == j or j in used or vertical != other or abs(span - size) > size * 0.1:
                continue
            gap, offset = (abs(x - u), abs(y - v)) if vertical else (abs(y - v), abs(x - u))
            if 0.08 * size <= gap <= 0.9 * size and offset < 0.1 * size:
                choices.append((gap, j, u, v))
        if choices:
            _, j, u, v = min(choices)
            used.update((i, j))
            dx, dy = (0, size / 2) if vertical else (size / 2, 0)
            yield part(
                "capacitor",
                [min(x, u) - dx, min(y, v) - dy, max(x, u) + dx, max(y, v) + dy],
                [(x, y), (u, v)],
            )


def bounds(obj):
    return [round(obj[key], 2) for key in ("x0", "top", "x1", "bottom")]


def kicad_report(page, rails):
    """Read literal KiCad metadata and contacts without evaluating embedded scripts."""
    entries = list(_component_properties(page))
    if not entries or len(entries) > 400:
        return None
    segments = [
        [n for pt in _paper_segment(s) for n in pt]
        for s in page.lines
        if s["stroking_color"] == KICAD_WIRE and (not s["width"] or not s["height"])
    ]
    if not segments:
        return None
    ends = {tuple(line[i : i + 2]) for line in segments for i in (0, 2)}
    dots = [
        center(bounds(c))
        for c in page.curves
        if c["stroking_color"] == KICAD_WIRE and filled_junction(c)
    ]
    items = []
    for name, value, box in entries:
        name = name.upper()
        match = REF.fullmatch(name)
        if not match:
            continue
        kind = PREFIXES.get(match[1], "unknown")
        if value == "IdealOpAmp":
            kind = "op-amp"
        elif "SPDT" in value.upper() or "ROTARY" in value.upper():
            kind = "selector"
        elif "PUSH" in value.upper():
            kind = "pushbutton"
        area = [box[k] for k in ("x0", "top", "x1", "bottom")]
        pins = [p for p, _ in _pin_contacts(page, area, ends)]
        item = part(kind, area, pins)
        item.update(id=name, text=value, label_box=area)
        if not pins:
            del item["shape"]
        if (literal := value_si(value, kind)) is not None:
            item["value_si"] = literal
        items.append(item)
    graph = trace_wires(
        segments,
        items,
        lambda x, y: any(hypot(a - x, b - y) < 0.25 for a, b in dots),
        tolerance=0.25,
        gap_limit=3,
    )
    return {"mode": "KiCad", "components": items, "ports": rails, **graph}


def vector_report(page, *, monotron=False):
    if len(page.chars) > 30000 or len(page.rects) > 1600 or len(page.curves) + len(page.lines) > 8000:
        raise ValueError("Too many objects. Crop the source page.")
    words = [
        {"text": word["text"], "box": bounds(word)}
        for word in page.extract_words(x_tolerance=1, y_tolerance=1)
    ]
    # The F references on this sheet denote JFETs. Reserve their model
    # captions before generic nearest-label matching can assign them to ICs.
    parts, rails = labels([w for w in words if not monotron or w["text"] != "2SK433"])
    if page.pdf.metadata.get("Producer") == "KiCad PDF" and (report := kicad_report(page, rails)):
        return report
    shapes = list(capacitor_pairs(page.rects))
    dots, segments, circles = set(), [], []
    for obj in page.curves + page.lines:
        points = [(round(x, 2), round(y, 2)) for x, y in obj["pts"]]
        box = bounds(obj)
        x, y, u, v = box
        w, h = u - x, v - y
        if zigzag(points):
            shapes.append(part("resistor", box, [points[0], points[-1]]))
            continue
        if len(points) >= 4 and points[0] == points[-1]:
            if len(points) == 5 and abs(w - h) < 0.3:
                if w < 5 and obj["fill"]:
                    dots.add(tuple(round(c) for c in center(box)))
                elif w >= 8:
                    circles.append(box)
            if len(points) == 4 and w > 2 and h > 2:
                for first, second, tip in (points[:3], points[1:], points[2:] + [points[1]]):
                    if (not monotron and abs(first[1]-second[1]) < .1
                            and abs(tip[0]-(x+u)/2) < .2):
                        if h >= 12 and .6 < w/h < 1.6:
                            shapes.append(part("op-amp",box,[(x+w/6,first[1]),(u-w/6,first[1]),tip]))
                        elif h < 12 and w > h and any(
                            p["kind"] in ("LED","diode") and
                            hypot(center(p["box"])[0]-tip[0], center(p["box"])[1]-tip[1])<4*w
                            for p in parts
                        ):
                            shapes.append(part("diode",box,[(tip[0],first[1]),tip]))
                        break
                    if abs(first[0] - second[0]) < 0.1 and abs(tip[1] - (y + v) / 2) < 0.2:
                        if w >= 12 and 0.6 < h / w < 1.6:
                            shapes.append(
                                part("op-amp", box, [(first[0], y + h / 6), (first[0], v - h / 6), tip])
                            )
                        elif w < 12 and h > w:
                            shapes.append(part("diode", box, [(first[0], tip[1]), tip]))
                        break
            continue
        # Preserve elbows and polylines, excluding diagonal symbol details.
        if any(x != u and y != v for (x, y), (u, v) in pairwise(points)):
            continue
        for a, b in pairwise(points):
            if hypot(a[0] - b[0], a[1] - b[1]) >= 1:
                segments.append([*min(a, b), *max(a, b)])
    if len(segments) > 1800 or len(circles) > 400 or len(shapes) > 800:
        raise ValueError("Too many lines. Crop to a single circuit.")
    if monotron:
        from circuit2dsp.monotron_symbols import recover_jfets, attach_delay

        jfets = recover_jfets(words, circles, segments)
    # Three contracting bars and a vertical stem mark a ground reference.
    bars = {(round((x + u) / 2, 1), round(y, 1)): u - x for x, y, u, v in segments if y == v}
    for x, y, u, v in segments:
        if x != u:
            continue
        width = bars.get((round(x, 1), round(v, 1)), 0)
        if not 5 <= width <= 40:
            continue
        below = sorted(
            (row, span)
            for (mid, row), span in bars.items()
            if abs(mid - x) < 0.2 and v + 0.5 < row < v + width * 0.75
        )
        if (
            len(below) >= 2
            and below[1][1] < below[0][1] < width
            and abs(2 * below[0][0] - below[1][0] - v) < 0.3
        ):
            rails.append({"label": "ground symbol", "point": [x, v]})
    # A three-lead circle near a Q reference is transistor evidence.
    for box in circles:
        cx, cy = center(box)
        radius = (box[2] - box[0]) / 2
        pins = []
        for x, y, u, v in segments:
            if hypot(x - u, y - v) < radius:
                continue
            for a, b in [((x, y), (u, v)), ((u, v), (x, y))]:
                if (
                    radius * 0.45 <= hypot(a[0] - cx, a[1] - cy) <= radius + 1
                    and hypot(b[0] - cx, b[1] - cy) > radius + 2
                ):
                    pins.append(a)
        if len(pins) == 3 and any(
            p["kind"] in ("transistor","MOSFET")
            and hypot(center(p["box"])[0] - cx, center(p["box"])[1] - cy) < 4 * radius
            for p in parts
        ):
            shapes.append(part("transistor", box, pins))
    if not monotron:
        attach_packages(parts, map(bounds, page.rects), segments)
    associate(parts, shapes)
    if not monotron:
        attach_terminals(parts, words, segments)
    if monotron:
        parts.extend(jfets)
        attach_delay(parts, [bounds(r) for r in page.rects], segments)
    graph = trace_wires(
        segments, parts, lambda x, y: (round(x), round(y)) in dots, tolerance=0.48, gap_limit=1.8
    )
    return {"components": parts, "ports": rails, "mode": "vector", **graph}
