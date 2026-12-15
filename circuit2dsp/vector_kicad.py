"""Recover supported second-order circuits from default-color KiCad PDF exports."""

from collections import defaultdict
from math import dist
import re

from circuit2dsp.vector_rc import KICAD_SYMBOL, KICAD_WIRE, filled_junction, orthogonal_segment, wire_graph


PROPERTY_PAIR = re.compile(
    rb'ShM\(\[\s*\["Reference = ([A-Za-z][A-Za-z0-9]*)"\],\s*'
    rb'\["Value = ([^"\r\n]{1,40})"\],\s*\]\);'
)
PASSIVE_VALUE = re.compile(r"\d+(?:\.\d+)?(?:meg|[kmunpM])?")


def _paper_segment(line):
    return orthogonal_segment((line["x0"], line["top"]), (line["x1"], line["bottom"]))


def _component_properties(page):
    for annotation in page.annots:
        payload = annotation["data"].get("A", {}).get("JS")
        match = PROPERTY_PAIR.fullmatch(payload) if isinstance(payload, bytes) else None
        if match:
            yield match[1].decode("ascii").lower(), match[2].decode("utf-8", errors="replace"), annotation


def _wire_groups(wires, dots):
    adjacency = wire_graph(wires, dots, 0.25)
    groups = {}
    for seed in range(len(wires)):
        pending = [seed]
        while pending:
            index = pending.pop()
            if index not in groups:
                groups[index] = seed
                pending.extend(adjacency[index])
    return groups


def _contains(box, item):
    return (box[0] <= item["x0"] <= item["x1"] <= box[2]
            and box[1] <= item["top"] <= item["bottom"] <= box[3])


def _pin_contacts(page, box, wire_ends):
    stems = [_paper_segment(line) for line in page.lines
             if line["stroking_color"] == KICAD_SYMBOL
             and (not line["width"] or not line["height"]) and _contains(box, line)]
    return sorted({(a, b) if a in wire_ends else (b, a) for a, b in stems
                   if (a in wire_ends) != (b in wire_ends)})


def _op_amp_pins(page, box, contacts, words):
    triangles = []
    for curve in page.curves:
        path = curve["path"]
        if (curve["stroking_color"] == KICAD_SYMBOL and _contains(box, curve)
                and [op[0] for op in path] == ["m", "l", "l", "l"] and path[0][1] == path[-1][1]):
            triangles.append([tuple(round(value, 2) for value in op[1]) for op in path[:-1]])
    if len(triangles) != 1:
        return []
    top, bottom, tip = sorted(triangles[0])
    if top[0] != bottom[0] or top[1] >= tip[1] or tip[1] >= bottom[1]:
        return []
    output = [outer for outer, inner in contacts if inner == tip and outer[0] > tip[0]]
    inputs = [(outer, inner) for outer, inner in contacts
              if inner[0] == top[0] and top[1] < inner[1] < bottom[1] and outer[0] < top[0]]
    if len(output) != 1 or len(inputs) != 2 or inputs[0][1][1] == inputs[1][1][1]:
        return []
    separation = abs(inputs[0][1][1] - inputs[1][1][1])
    signed = []
    for sign in ("-", "+"):
        matches = [word for word in words if word["text"] == sign and _contains(box, word)
                   and top[0] <= word["x0"] <= tip[0]]
        if len(matches) != 1:
            return []
        glyph = matches[0]
        midpoint = (glyph["top"] + glyph["bottom"]) / 2
        near = [point for point, inner in inputs if abs(inner[1] - midpoint) < separation / 3]
        if len(near) != 1:
            return []
        signed.extend(near)
    return output + signed if len(set(signed)) == 2 else []


def trace_kicad(page):
    """Use literal KiCad fields and derive nets from drawn wires and pin contacts."""
    if page.pdf.metadata.get("Producer") != "KiCad PDF":
        return None
    parts = list(_component_properties(page))
    kinds = "".join(sorted(name[0] for name, _, _ in parts))
    if not {"l", "o"}.intersection(kinds):
        return None

    def reject(reason):
        raise ValueError(f"KiCad drawing: {reason}.")

    if (kinds not in ("clr", "ccorr") or any(not re.fullmatch(r"[rclo][0-9]+", name)
                                            for name, _, _ in parts) or page.images):
        reject("expected a series RLC filter or an ideal Sallen-Key stage")
    wires = [_paper_segment(line) for line in page.lines if line["stroking_color"] == KICAD_WIRE]
    if not 4 <= len(wires) <= 80:
        reject("expected straight wires in the default color theme")
    dots = []
    for curve in page.curves:
        if curve["stroking_color"] != KICAD_WIRE:
            continue
        width, height = curve["width"], curve["height"]
        if not (filled_junction(curve) and 1 <= min(width, height)
                and max(width, height) <= min(4, 1.2 * min(width, height))):
            reject("unsupported wire or junction mark")
        dots.append(((curve["x0"] + curve["x1"]) / 2, (curve["top"] + curve["bottom"]) / 2))

    groups = _wire_groups(wires, dots)
    ends = defaultdict(list)
    for index, segment in enumerate(wires):
        for point in segment:
            ends[point].append(index)

    def group_at(point):
        attached = {groups[index] for index in ends[point]}
        if len(attached) != 1:
            reject("ambiguous connection at an unmarked crossing")
        return attached.pop()

    nodes = {}
    anchors = set()
    words = page.extract_words()
    for label, node in (("IN", "in"), ("OUT", "out"), ("GND", "0")):
        points = {point for word in words if word["text"] == label for point in ends
                  if dist((word["x0"], word["bottom"]), point) <= 0.15}
        if len(points) != 1:
            reject(f"missing or ambiguous {label} wire label")
        point = points.pop()
        group = group_at(point)
        if group in nodes:
            reject("conflicting wire labels")
        nodes[group] = node
        anchors.add(point)

    rows = []
    origins = {}
    contacts = set()
    used_groups = set()
    for name, value, bounds in parts:
        box = [bounds[k] for k in ("x0", "top", "x1", "bottom")]
        stems = _pin_contacts(page, box, ends)
        op_amp = name.startswith("o")
        if op_amp:
            if value != "IdealOpAmp":
                reject("only the three-pin IdealOpAmp model is supported")
            pins = _op_amp_pins(page, box, stems, words)
            if not pins or contacts.intersection(pins):
                reject("could not resolve the op-amp output and signed inputs")
            literal = ()
        else:
            if not PASSIVE_VALUE.fullmatch(value):
                reject(f"unsupported value for {name.upper()}")
            pins = [outer for outer, _ in stems]
            if len(set(pins)) != 2 or len(pins) != 2 or contacts.intersection(pins):
                reject(f"missing or ambiguous pin connection for {name.upper()}")
            literal = (value[:-1] + "meg" if value.endswith("M") else value.lower(),)
        pin_groups = [group_at(point) for point in pins]
        if op_amp:
            output, minus, plus = pin_groups
            if nodes.get(output) != "out" or output != minus or plus in nodes:
                reject("the ideal follower requires OUT feedback to the inverting input")
        elif len(set(pin_groups)) != 2:
            reject(f"{name.upper()} has both ends on one node")
        contacts.update(pins)
        used_groups.update(pin_groups)
        origins[name] = {"label": box, "terminals": pins}
        rows.append((name, pin_groups, literal))

    if used_groups != set(groups.values()) or not nodes.keys() <= used_groups:
        reject("wire group has no component terminal")
    internal = used_groups - nodes.keys()
    if len(internal) != (1 if kinds == "clr" else 2):
        reject("unexpected number of internal nodes in the filter")
    nodes.update(zip(sorted(internal), "ab"))
    for point in ends.keys() - contacts - anchors:
        if sum(all(lo <= v <= hi for lo, v, hi in zip(a, point, b)) for a, b in wires) < 2:
            reject("wire endpoint has no terminal, label or junction")

    netlist = "\n".join(" ".join((name, *(nodes[group] for group in pin_groups), *value))
                        for name, pin_groups, value in rows)
    return netlist, origins
