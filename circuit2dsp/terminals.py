"""Associate visible terminal marks with vector symbols before wire tracing."""

from math import dist
import re

from circuit2dsp.inspection_labels import center

ROLES = {
    "transistor": {"B": "base", "C": "collector", "E": "emitter"},
    "MOSFET": {"G": "gate", "D": "drain", "S": "source"},
    "op-amp": {"+": "positive", "-": "negative", "−": "negative"},
    "diode": {"A": "anode", "K": "cathode"},
    "LED": {"A": "anode", "K": "cathode"},
}


def attach_terminals(parts, words, segments):
    """Reject ambiguous neighbours and repeated names. Never assume a package pinout."""
    candidates = {}
    for i, part in enumerate(parts):
        pins = part.get("pins", [])
        if not pins:
            continue
        kind = part["kind"]
        if kind == "potentiometer" and len(pins) == 2:
            attach_wiper(part, segments)
        if kind in ("diode", "LED") and len(pins) == 2:
            mark_bar(part, segments)
        if kind not in ROLES and kind != "IC":
            continue
        x, y, u, v = part["box"]
        for word in words:
            text = word["text"].upper()
            if kind == "IC":
                role = text if re.fullmatch("[1-9][0-9]?", text) else None
            else:
                role = ROLES[kind].get(text)
            if not role:
                continue
            point = center(word["box"])
            radius = min(9, max(u - x, v - y) * 0.38)
            near = [j for j, p in enumerate(pins) if dist(point, p["point"]) < radius]
            if near:
                candidates.setdefault(tuple(word["box"]), []).extend((i, j, role) for j in near)
    unique = [hits[0] for hits in candidates.values() if len(hits) == 1]
    for i, j, role in unique:
        if sum(a == i and (b == j or name == role) for a, b, name in unique) != 1:
            continue
        pins = parts[i]["pins"]
        if pins[j].get("role", role) != role or any(
            pin.get("role") == role for k, pin in enumerate(pins) if k != j
        ):
            parts[i]["terminal_conflict"] = True
            continue
        pins[j].update(role=role, role_evidence="printed mark")
    for part in parts:
        pins = part.get("pins", [])
        if (
            part["kind"] == "op-amp"
            and len(pins) == 3
            and {p.get("role") for p in pins[:2]} == {"positive", "negative"}
        ):
            pins[2].update(role="output", role_evidence="triangle tip")


def mark_bar(part, segments):
    a, k = part["pins"]
    x, y = k["point"]
    vertical = x == a["point"][0]
    span = dist(a["point"], k["point"])
    for left, top, right, bottom in segments:
        if vertical != (top == bottom):
            continue
        if (
            dist((x, y), ((left + right) / 2, (top + bottom) / 2)) <= 0.5
            and 0.6 * span <= right - left + bottom - top <= 2.5 * span
        ):
            a.update(role="anode", role_evidence="triangle and bar")
            k.update(role="cathode", role_evidence="triangle and bar")
            return


def attach_wiper(part, segments):
    a, b = part["pins"]
    vertical = a["point"][0] == b["point"][0]
    cx, cy = center(part["box"])
    span = dist(a["point"], b["point"])
    choices = set()
    for x, y, u, v in segments:
        if (y == v) != vertical:
            continue
        for p, q in [((x, y), (u, v)), ((u, v), (x, y))]:
            if dist(p, (cx, cy)) < 0.27 * span and dist(q, (cx, cy)) > 0.45 * span:
                choices.add(p)
    if len(choices) == 1:
        part["pins"].append(
            {
                "point": list(choices.pop()),
                "role": "wiper",
                "role_evidence": "central perpendicular lead",
            }
        )
