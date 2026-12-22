"""Read an isolated orthogonal RC drawing with IEC resistor and capacitor symbols."""
from collections import defaultdict
from itertools import combinations
from math import dist
import re


def read_vector_rc(page):
    return trace_vector_rc(page)[0]


def vector_words(page, scale):
    words = page.extract_words(return_chars=True, x_tolerance=3 * scale, y_tolerance=3 * scale)
    for word in words:
        a, b, *_ = word["chars"][0]["matrix"]
        if (a < 0 and word["upright"]) or (b > 0 and not word["upright"]):
            word["text"] = word["text"][::-1]
    return words


def rc_label_words(page, scale):
    words = vector_words(page, scale)
    if page.pdf.metadata.get("Producer") == "KiCad PDF":
        # KiCad can place rotated fields on one baseline, yielding a joined word.
        separated = []
        for word in words:
            match = None
            if not word["upright"]:
                match = re.fullmatch(r"(\d+(?:\.\d+)?(?:meg|[kmunpM])?)([RC]\d+)", word["text"])
            if match:
                separated.extend({**word, "text": field} for field in match.groups())
            else:
                separated.append(word)
        words = separated
    return words


def word_center(word):
    return ((word["x0"] + word["x1"]) / 2, (word["top"] + word["bottom"]) / 2)


def read_rc_label(words, kind, body_center, scale):
    """Associate one local designator and value with a detected symbol."""
    unit = r"(?:ohms?|Ω)?" if kind == "R" else r"F?"
    refs = [w for w in words if re.fullmatch(kind + r"\d+", w["text"], re.I)]
    if len(refs) != 1 or dist(word_center(refs[0]), body_center) > 45 * scale:
        raise ValueError("Vector RC drawing: missing or ambiguous component designator.")
    reference = refs[0]
    values = []
    for word in words:
        raw = word["text"].replace("µ", "u").replace("μ", "u")
        match = re.fullmatch(r"(\d+(?:\.\d+)?)(meg|[kmunpM]?)" + unit, raw, re.I)
        distance = dist(word_center(reference), word_center(word))
        if match and raw != "0" and distance <= 40 * scale:
            values.append((distance, match, word))
    values.sort(key=lambda entry: entry[0])
    if not values or (len(values) > 1 and values[1][0] - values[0][0] < 3 * scale):
        raise ValueError("Vector RC drawing: missing or ambiguous component value.")
    _, match, word = values[0]
    number, suffix = match.groups()
    suffix = "meg" if suffix == "M" else suffix.lower()
    return reference["text"].lower(), number + suffix, reference, word


def wire_graph(wires, dots, dot_tolerance):
    """Connect wire segments, keeping the two axes separate at unmarked crosses."""
    axes = [0 if a[1] == b[1] else 1 for a, b in wires]
    contacts = defaultdict(set)
    graph = [set() for _ in wires]
    crossings = set()

    def on(point, segment):
        return all(lo <= value <= hi for lo, value, hi in zip(segment[0], point, segment[1]))

    for point in {end for wire in wires for end in wire}:
        contacts[point].update(i for i, wire in enumerate(wires) if on(point, wire))
    for i, j in combinations(range(len(wires)), 2):
        if axes[i] == axes[j]:
            continue
        h, v = (i, j) if axes[i] == 0 else (j, i)
        point = (wires[v][0][0], wires[h][0][1])
        if on(point, wires[h]) and on(point, wires[v]):
            crossings.add(point)
            contacts[point].update((h, v))

    marked = set()
    for dot in dots:
        candidates = [point for point in crossings if dist(point, dot) <= dot_tolerance]
        if len(candidates) != 1:
            raise ValueError("Vector RC drawing: junction dot does not identify one wire intersection.")
        marked.add(candidates[0])

    for point, segments in contacts.items():
        arms = {(axes[i], end[axes[i]] > point[axes[i]])
                for i in segments for end in wires[i] if end[axes[i]] != point[axes[i]]}
        for i, j in combinations(segments, 2):
            if axes[i] == axes[j] or len(arms) < 4 or point in marked:
                graph[i].add(j)
                graph[j].add(i)
    return graph


def filled_junction(curve):
    operators = [op[0] for op in curve["path"]]
    return curve["fill"] and operators in (["m", "c", "c", "c", "c", "h"], ["m", "c", "c", "c", "c"])


def ground_symbols(lines, scale):
    """Find the three-bar ground symbol and return its bars and physical leads."""
    shapes = []
    for axis in (0, 1):
        across = 1 - axis
        parallel = [(i, a[across], (a[axis] + b[axis]) / 2, b[axis] - a[axis])
                    for i, (a, b) in enumerate(lines) if a[across] == b[across]]
        for triple in combinations(parallel, 3):
            first, second, third = sorted(triple, key=lambda bar: bar[3], reverse=True)
            i, level, center, length = first
            step = second[1] - level
            next_step = third[1] - second[1]
            if (not 6 * scale <= length <= 24 * scale
                    or not scale <= abs(step) <= 6 * scale
                    or not scale <= abs(next_step) <= 6 * scale
                    or not 0.5 <= next_step / step <= 2.0
                    or any(abs(bar[2] - center) > 0.25 * scale for bar in (second, third))
                    or not 0.45 * length <= second[3] <= 0.85 * length
                    or not 0.25 * length <= third[3] <= 0.75 * second[3]):
                continue
            anchor = (center, level) if axis == 0 else (level, center)
            shapes.append(({i, second[0], third[0]}, anchor, across, step))

    bars = set()
    for indices, _, _, _ in shapes:
        if bars & indices:
            raise ValueError("Vector RC drawing: ambiguous ground symbol bars.")
        bars.update(indices)

    leads = []
    for indices, anchor, across, step in shapes:
        contacts = 0
        for i, wire in enumerate(lines):
            if i in bars:
                continue
            if not any(segments_meet(wire, lines[j]) for j in indices):
                continue
            a, b = wire
            if anchor in wire:
                other = b if a == anchor else a
                if a[1 - across] == b[1 - across] and (other[across] - anchor[across]) * step < 0:
                    contacts += 1
                    continue
            raise ValueError("Vector RC drawing: unexpected wire contact at ground symbol.")
        if not contacts:
            raise ValueError("Vector RC drawing: ground symbol has no connected lead.")
        if contacts > 1:
            raise ValueError("Vector RC drawing: ambiguous ground symbol lead.")
        leads.append(anchor)
    return bars, leads


def segments_meet(first, second):
    return all(a <= d and c <= b for a, b, c, d in zip(first[0], first[1], second[0], second[1]))


def orthogonal_segment(start, end):
    a, b = sorted(tuple(round(value, 2) for value in point) for point in (start, end))
    if a == b or (a[0] != b[0] and a[1] != b[1]):
        raise ValueError("Vector RC drawing: unsupported diagonal or zero-length wire.")
    return a, b


def path_segments(path):
    """Split a stroked path into wire segments without crossing move operations."""
    segments = []
    previous = None
    for operator, point in path:
        if operator == "l" and previous is not None:
            segments.append(orthogonal_segment(previous, point))
        previous = point
    return segments


def triangular_ground_lead(points, lines, scale):
    """Resolve a closed, centered triangle with a single lead at its base."""
    points = [tuple(round(value, 2) for value in point) for point in points]
    for a, b in combinations(points, 2):
        axis = 0 if a[1] == b[1] else 1
        across = 1 - axis
        if a[across] != b[across]:
            continue
        tip, = (point for point in points if point not in (a, b))
        anchor = tuple((x + y) / 2 for x, y in zip(a, b))
        depth = tip[across] - anchor[across]
        if (6 * scale <= dist(a, b) <= 24 * scale
                and 3 * scale <= abs(depth) <= 16 * scale
                and abs(tip[axis] - anchor[axis]) <= 0.25 * scale):
            bounds = tuple(tuple(fn(values) for values in zip(*points)) for fn in (min, max))
            contacts = [wire for wire in lines if segments_meet(wire, bounds)]
            if not contacts:
                raise ValueError("Vector RC drawing: ground symbol has no connected lead.")
            if len(contacts) == 1 and anchor in contacts[0]:
                other = next(p for p in contacts[0] if p != anchor)
                if other[axis] == anchor[axis] and (other[across] - anchor[across]) * depth < 0:
                    return anchor
            raise ValueError("Vector RC drawing: unexpected wire contact at ground symbol.")
    raise ValueError("Vector RC drawing: unsupported triangular ground shape.")


KICAD_WIRE = (0.0, 0.588235, 0.0)
KICAD_SYMBOL = (0.517647, 0.0, 0.0)


def kicad_components(page, terminals, kind):
    """Read the literal reference/value pair in KiCad property popups."""
    matches = []
    for annotation in page.annots:
        if not all(annotation["x0"] <= x <= annotation["x1"]
                   and annotation["top"] <= y <= annotation["bottom"] for x, y in terminals):
            continue
        payload = annotation["data"].get("A", {}).get("JS")
        if not isinstance(payload, bytes):
            continue
        match = re.fullmatch(
            rb'ShM\(\[\s*\["Reference = ([RC][0-9]+)"\],\s*\["Value = ([^"\r\n]{1,40})"\],\s*\]\);',
            payload,
        )
        if match and match[1].startswith(kind.encode()):
            matches.append((match[1].decode().lower(), match[2].decode("utf-8", errors="replace"), annotation))
    return matches


def monochrome_kicad_geometry(page):
    """Recover RC strokes using KiCad net popup bounds and physical contacts."""
    def bounds(item):
        return (item["x0"], item["top"], item["x1"], item["bottom"])

    net_boxes = []
    for item in page.annots:
        payload = item["data"].get("A", {}).get("JS")
        if isinstance(payload, bytes) and payload.startswith(b'ShM([\n["Net = /'):
            net_boxes.append(bounds(item))

    wires = []
    for line in page.lines:
        pad = 3.5 * line["linewidth"]
        box = tuple(edge + direction * pad for edge, direction in zip(bounds(line), (-1, -1, 1, 1)))
        if any(max(abs(a - b) for a, b in zip(box, candidate)) < 0.02 for candidate in net_boxes):
            wires.append(line)
    ends = {point for line in wires
            for point in orthogonal_segment((line["x0"], line["top"]), (line["x1"], line["bottom"]))}
    stems = []
    inner = set()
    for line in page.lines:
        if line in wires or (line["width"] and line["height"]):
            continue
        a, b = orthogonal_segment((line["x0"], line["top"]), (line["x1"], line["bottom"]))
        if (a in ends) != (b in ends):
            stems.append(line)
            inner.add(b if a in ends else a)
    plates = [line for line in page.lines if line not in wires and line not in stems
              and not (line["width"] and line["height"])
              and (round((line["x0"] + line["x1"]) / 2, 2),
                   round((line["top"] + line["bottom"]) / 2, 2)) in inner]
    if len(wires) < 3 or len(stems) != 4 or len(plates) != 2:
        raise ValueError("Vector RC drawing: unresolved monochrome KiCad wire or symbol.")
    return wires, stems + plates


def trace_vector_rc(page):
    def reject(reason):
        raise ValueError(f"Vector RC drawing: {reason}.")

    kicad = page.pdf.metadata.get("Producer") == "KiCad PDF"
    monochrome = kicad and bool(page.lines) and all(
        line["stroking_color"] == (0.0, 0.0, 0.0) for line in page.lines
    )
    bare_monochrome = monochrome and not page.annots
    if monochrome and not bare_monochrome:
        wire_lines, symbol_lines = monochrome_kicad_geometry(page)
    elif kicad and not bare_monochrome:
        wire_lines = [line for line in page.lines if line["stroking_color"] == KICAD_WIRE]
        symbol_lines = [line for line in page.lines if line["stroking_color"] == KICAD_SYMBOL]
    rectangles = [rect for rect in page.rects if not kicad or monochrome or rect["stroking_color"] == KICAD_SYMBOL]
    junctions = []
    triangles = []
    lines = []
    for curve in page.curves:
        if kicad and not monochrome and curve["stroking_color"] not in (KICAD_WIRE, KICAD_SYMBOL):
            continue
        if filled_junction(curve):
            junctions.append(curve)
            continue
        path = curve["path"]
        if (curve["stroke"] and not curve["fill"]
                and [op[0] for op in path] == ["m", "l", "l", "h"]
                and len({op[1] for op in path[:3]}) == 3):
            triangles.append([op[1] for op in path[:3]])
            continue
        if (curve["stroke"] and not curve["fill"] and path[0][0] == "m"
                and all(op[0] in ("m", "l") for op in path)):
            lines.extend(path_segments(path))
            continue
        points = [op[1] for op in path if op[0] in ("m", "l")]
        corners = {(x, y) for x in (curve["x0"], curve["x1"])
                   for y in (curve["top"], curve["bottom"])}
        if (len(points) != 4 or set(points) != corners or path[-1][0] != "h"
                or any(op[0] not in ("m", "l", "h") for op in path)
                or any(a[0] != b[0] and a[1] != b[1] for a,b in zip(points, points[1:]+points[:1]))):
            reject("unsupported vector path")
        rectangles.append(curve)
    if len(rectangles) != 1 or page.images:
        reject("expected one rectangular resistor, two capacitor plates and straight wires")
    rect = rectangles[0]
    x, y, w, h = rect["x0"], rect["top"], rect["width"], rect["height"]
    if min(w,h) <= 0 or max(w,h) < 1.5 * min(w,h):
        reject("ambiguous resistor shape")
    scale = min(w, h) / 12
    words = rc_label_words(page, scale)
    if bare_monochrome:
        # KiCad renders selectable text and matching visible glyph strokes.
        # Discard only strokes wholly inside the padded text bounds.
        padding = 5 * scale
        net_labels = [word for word in words if re.fullmatch(r"IN|OUT|GND|0", word["text"], re.I)]
        # The selectable label starts on the wire axis. Its padded box can
        # overlap a short vertical wire and the adjoining component stem.
        label_axes = [word["x0"] for word in net_labels if word["upright"]]
        drawing_lines = [
            line for line in page.lines
            if (line["width"] == 0 and any(abs(line["x0"] - axis) < 0.01 for axis in label_axes))
            or not any(word["x0"] - padding <= line["x0"] <= line["x1"] <= word["x1"] + padding
                       and word["top"] - padding <= line["top"] <= line["bottom"] <= word["bottom"] + padding
                       for word in words)
        ]
    else:
        drawing_lines = wire_lines + symbol_lines if kicad else page.lines
    lines.extend(orthogonal_segment((line["x0"], line["top"]), (line["x1"], line["bottom"]))
                 for line in drawing_lines)
    if not 4 <= len(lines) <= 80:
        reject("expected straight RC wires and capacitor plates")
    dots = []
    for junction in junctions:
        dw, dh = junction["width"], junction["height"]
        if not (scale <= min(dw, dh) and max(dw, dh) <= (7 if kicad else 6) * scale
                and max(dw, dh) <= 1.2 * min(dw, dh)):
            reject("unsupported filled junction shape")
        dots.append(((junction["x0"] + junction["x1"]) / 2,
                     (junction["top"] + junction["bottom"]) / 2))
    bars, ground_leads = ground_symbols(lines, scale)
    ground_leads.extend(triangular_ground_lead(points, lines, scale) for points in triangles)
    lines = [line for i, line in enumerate(lines) if i not in bars]
    pins = ([(x,y+h/2),(x+w,y+h/2)] if w>h else [(x+w/2,y),(x+w/2,y+h)])
    center = lambda pair: tuple((a+b)/2 for a,b in zip(*pair))
    ends = {p for line in lines for p in line}
    def snap(point):
        nearby = [p for p in ends if dist(p,point)<=0.6 * scale]
        if len(nearby)!=1:
            reject("missing or ambiguous component terminal")
        return nearby[0]
    rp = list(map(snap,pins))
    plates = []
    for i,j in combinations(range(len(lines)),2):
        a,b = lines[i]; c,d = lines[j]
        horizontal = a[1]==b[1]
        axis = 0 if horizontal else 1
        if a[axis]!=c[axis] or b[axis]!=d[axis] or (c[1]==d[1])!=horizontal:
            continue
        gap=dist(a,c)
        if not scale <= gap <= dist(a,b)*0.75:
            continue
        midpoints = [center(lines[k]) for k in (i,j)]
        if all(any(dist(m,p)<=0.6 * scale for p in ends) for m in midpoints):
            plates.append((i,j,midpoints))
    if len(plates)!=1:
        reject("could not identify one wired pair of capacitor plates")
    i,j,mids=plates[0]
    cp=list(map(snap,mids))
    wires = [line for k, line in enumerate(lines) if k not in (i, j)]
    vertices = {point for wire in wires for point in wire}
    graph = wire_graph(wires, dots, 0.6 * scale)

    def endpoint_segments(point):
        return [i for i, wire in enumerate(wires) if point in wire]

    def connected(seed):
        seen = set()
        stack = [seed]
        while stack:
            segment = stack.pop()
            if segment not in seen:
                seen.add(segment)
                stack.extend(graph[segment])
        return seen

    nets = {}

    def label_net(point, node):
        seeds = endpoint_segments(point)
        segments = connected(seeds[0])
        if not set(seeds) <= segments:
            reject("net label touches an unmarked crossing")
        for segment in segments:
            if segment in nets and nets[segment] != node:
                reject("conflicting net labels")
            nets[segment] = node

    for point in ground_leads:
        if not endpoint_segments(point):
            reject("ground symbol does not terminate on a wire")
        label_net(point, "0")

    kicad_wires = set()
    if kicad and not bare_monochrome:
        kicad_wires = {orthogonal_segment((line["x0"], line["top"]), (line["x1"], line["bottom"]))
                       for line in wire_lines}

    corner_offsets = []
    kicad_ends = {point for wire in kicad_wires for point in wire}
    for node, pattern in [("in", "IN"), ("out", "OUT"), ("0", "GND|0")]:
        labels = [word for word in words if re.fullmatch(pattern, word["text"], re.I)]
        if not labels and node == "0" and ground_leads:
            continue
        if len(labels) != 1:
            reject("supply IN and OUT labels and a GND label or connected ground symbol")
        label = labels[0]
        corner = (label["x0"], label["bottom"])
        anchor = corner if bare_monochrome and label["upright"] else word_center(label)
        points = sorted((dist(anchor, p), p) for p in vertices)
        if points[0][0] > 30 * scale:
            reject("ambiguous net label")
        nearby = tuple(sorted(p for distance, p in points if distance - points[0][0] < 2 * scale))
        if len(nearby) > 1:
            # A KiCad label can be centered between both ends of a short lead.
            # Resolve only a single wire with a distinct endpoint at the text origin.
            if nearby not in kicad_wires or not label["upright"]:
                reject("ambiguous net label")
            points = sorted((dist(corner, p), p) for p in vertices)
            # Newer KiCad PDF fonts offset the glyph box from the wire anchor.
            # Correct only a shared offset measured from already resolved IN/OUT.
            if node == "0" and points[0][0] > 0.15 and len(corner_offsets) == 2:
                first, second = corner_offsets
                if dist(first, second) <= 0.02 and all(dist(shift, (0, 0)) <= 0.5
                                                       for shift in corner_offsets):
                    calibrated = tuple(c + (a + b) / 2 for c, a, b in zip(corner, first, second))
                    points = sorted((dist(calibrated, p), p) for p in vertices)
            if points[0][1] not in nearby or points[0][0] > 0.15 or points[1][0] - points[0][0] < 2 * scale:
                reject("ambiguous net label")
        elif node in ("in", "out") and label["upright"] and points[0][1] in kicad_ends:
            corner_offsets.append(tuple(p - c for p, c in zip(points[0][1], corner)))
        label_net(points[0][1], node)

    if len(nets) != len(wires):
        reject("unresolved wire or terminal")
    terminal_nets = {}
    for point in rp + cp:
        labels = {nets[i] for i in endpoint_segments(point)}
        if len(labels) != 1:
            reject("unresolved or ambiguous component terminal")
        terminal_nets[point] = labels.pop()
    rows=[]
    origins = {}
    if bare_monochrome:
        wire_ends = {point for point in vertices if len(endpoint_segments(point)) > 1}
    elif kicad:
        wire_ends = {point for wire in kicad_wires for point in wire}
    for kind,terminals,unit in [('R',rp,r'(?:ohms?|Ω)?'),('C',cp,r'F?')]:
        source_terminals = terminals
        if kicad:
            # Symbol pin stems connect the body terminals to the wire endpoints.
            source_terminals = []
            for terminal in terminals:
                contacts = {point for wire in wires if terminal in wire for point in wire
                            if point != terminal and point in wire_ends}
                if len(contacts) != 1:
                    reject("missing or ambiguous KiCad pin connection")
                source_terminals.append(contacts.pop())
            matches = kicad_components(page, terminals, kind)
            if len(matches) > 1:
                reject("ambiguous KiCad component properties")
            if matches:
                name, value, annotation = matches[0]
                match = re.fullmatch(r'(\d+(?:\.\d+)?)(meg|[kmunpM]?)'+unit, value, re.I)
                if not match:
                    reject("unsupported KiCad component value")
                number, suffix = match.groups()
                suffix = "meg" if suffix == "M" else suffix.lower()
                origins[name] = {"label": [annotation[k] for k in ("x0", "top", "x1", "bottom")],
                                 "terminals": source_terminals}
                rows.append(" ".join([name, *(terminal_nets[p] for p in terminals), number + suffix]))
                continue
        name, value, reference, _ = read_rc_label(words, kind, center(terminals), scale)
        origins[name] = {"label": [reference[k] for k in ("x0", "top", "x1", "bottom")],
                         "terminals": source_terminals}
        rows.append(" ".join([name, *(terminal_nets[p] for p in terminals), value]))
    return "\n".join(rows), origins
