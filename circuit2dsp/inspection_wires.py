"""Group observed orthogonal wire segments without completing missing strokes."""

from collections import defaultdict
from math import isfinite


def trace_wires(segments, symbols, dotted, *, tolerance, gap_limit):
    """Return provisional nets. Perpendicular interiors join only at a dot."""
    if len(segments) > 1800:
        raise ValueError("Too many wire segments. Crop to a smaller circuit.")
    parents = list(range(len(segments)))

    def root(i):
        while parents[i] != i:
            parents[i] = parents[parents[i]]
            i = parents[i]
        return i

    def join(i, j):
        parents[root(i)] = root(j)

    axes = []
    buckets = defaultdict(list)
    for i, (x, y, u, v) in enumerate(segments):
        if not all(isfinite(n) and abs(n) <= 10000 for n in (x, y, u, v)):
            raise ValueError("Wire coordinates exceed the page limit.")
        horizontal = y == v
        pos, start, end = (y, x, u) if horizontal else (x, y, v)
        axes.append((horizontal, pos, start, end))
        for cell in range(int(start // 40), int(end // 40) + 1):
            buckets[(horizontal, cell)].append(i)
    gaps, contacts = [], {}
    groups = defaultdict(list)
    for i, (horizontal, pos, start, end) in enumerate(axes):
        groups[horizontal].append((pos, start, end, i))

    def in_body(x, y):
        for s in symbols:
            if "shape" in s:
                a, b, c, d = s["box"]
                if a - tolerance <= x <= c + tolerance and b - tolerance <= y <= d + tolerance:
                    return True
        return False

    for group in groups.values():
        group.sort()
        for index, (pos, start, end, i) in enumerate(group):
            for other, left, right, j in group[index + 1 :]:
                if other - pos > tolerance:
                    break
                gap = max(start, left) - min(end, right)
                if gap <= tolerance:
                    join(i, j)
                elif gap <= gap_limit and abs(pos - other) < 0.5 and len(gaps) < 200:
                    mid = (max(start, left) + min(end, right)) / 2
                    x, y = (mid, pos) if axes[i][0] else (pos, mid)
                    if not in_body(x, y):
                        gaps.append({"point": [x, y], "width": gap, "segments": [i, j]})

    # A PDF can split either stroke at a crossing. Measure continuous
    # extents before any perpendicular junctions change the groups.
    limits = {}
    for i, (_, _, start, end) in enumerate(axes):
        a, b = limits.get(root(i), (start, end))
        limits[root(i)] = min(a, start), max(b, end)
    spans = [limits[root(i)] for i in range(len(axes))]
    for i, (horizontal, pos, start, end) in enumerate(axes):
        if horizontal:
            continue
        candidates = set()
        for k in range(int((pos - tolerance) // 40), int((pos + tolerance) // 40) + 1):
            candidates.update(buckets[True, k])
        for j in candidates:
            _, row, left, right = axes[j]
            if (
                left - tolerance <= pos <= right + tolerance
                and start - tolerance <= row <= end + tolerance
            ):
                x0, x1 = spans[j]
                y0, y1 = spans[i]
                inside_h = x0 + tolerance < pos < x1 - tolerance
                inside_v = y0 + tolerance < row < y1 - tolerance
                if len(contacts) >= 4000:
                    raise ValueError("Too many crossings. Crop the drawing.")
                point = (pos, row)
                if inside_h and inside_v and not dotted(pos, row):
                    contacts[point] = "crossing"
                    continue
                join(i, j)
                if inside_h or inside_v or dotted(pos, row):
                    contacts[point] = "junction"

    nets = {}
    wires = []
    for i, segment in enumerate(segments):
        name = nets.setdefault(root(i), f"W{len(nets) + 1}")
        wires.append({"line": segment, "net": name})
    for symbol in symbols:
        for pin in symbol.get("pins", []):
            x, y = pin["point"]
            choices = set()
            for i, (horizontal, pos, start, end) in enumerate(axes):
                along, across = (x, y) if horizontal else (y, x)
                if abs(pos - across) <= tolerance and start - tolerance <= along <= end + tolerance:
                    choices.add(wires[i]["net"])
            pin["net"] = choices.pop() if len(choices) == 1 else None
    gaps = [g for g in gaps if len({root(i) for i in g["segments"]}) > 1]
    return {
        "wires": wires,
        "contacts": [{"point": list(p), "type": t} for p, t in contacts.items()],
        "possible_gaps": gaps,
    }


def assign_ports(report):
    """Keep repeated power labels separate until their net identity is verified."""
    if len(report["ports"]) > 500:
        raise ValueError("Too many supply or port labels. Crop the drawing.")
    for port in report["ports"]:
        if "point" in port:
            x, y = port["point"]
            limit = 1
        else:
            x, y, u, v = port["box"]
            limit = min(v - y, u - x) * 1.3
            y = v
        candidates = {}
        for wire in report["wires"]:
            a, b, c, d = wire["line"]
            if report.get("mode") == "pen strokes":
                dx, dy = c - a, d - b
                length2 = dx * dx + dy * dy
                t = ((x - a) * dx + (y - b) * dy) / max(1, length2)
                t = min(1, max(0, t))
                gap = max(abs(x - a - t * dx), abs(y - b - t * dy))
            else:
                gap = max(a - x, x - c, b - y, y - d, 0)
            if gap <= limit:
                candidates[wire["net"]] = min(gap, candidates.get(wire["net"], limit))
        order = sorted((gap, net) for net, gap in candidates.items())
        port["net"] = (
            order[0][1]
            if order and (len(order) == 1 or order[1][0] - order[0][0] > limit * 0.25)
            else None
        )


def ac_anchor_hints(report):
    """Suggest wires under the AC review convention of one grounded voltage source."""
    parts = report["components"]
    if report["possible_gaps"] or not 3 <= len(parts) <= 33:
        return None
    sources = [p for p in parts if p["kind"] == "source candidate"]
    if len(sources) != 1:
        return None
    hint = sources[0].get("polarity_hint", {})
    if hint.get("mark") != "positive" or sources[0].get("value_hint", {}).get("text", "").endswith("A"):
        return None
    seen = {w["net"] for w in report["wires"]}
    links = defaultdict(list)
    for part in parts:
        if part["kind"] not in ("source candidate", "resistor", "capacitor", "inductor"):
            return None
        pins = [pin.get("net") for pin in part.get("pins", [])]
        if len(pins) != 2 or len(set(pins)) != 2 or not all(n and n in seen for n in pins):
            return None
        a, b = pins
        links[a].append(b)
        links[b].append(a)
    source = {p["net"] for p in sources[0]["pins"]}
    drive = hint.get("first")
    if drive not in source or any(len(neighbors) < 2 for neighbors in links.values()):
        return None
    ground = (source - {drive}).pop()
    reachable = set()
    pending = [drive]
    while pending:
        node = pending.pop()
        if node not in reachable:
            reachable.add(node)
            pending.extend(links[node])
    if reachable != set(links) or not 3 <= len(links) <= 14:
        return None
    outputs = reachable - source
    for port in report.get("ports", []):
        label, net = port["label"], port.get("net")
        if label in ("GND", "AGND", "DGND", "ground symbol") and net != ground:
            return None
        if label == "IN" and net != drive:
            return None
        if label == "OUT":
            outputs &= {net}
    if len(outputs) == 1:
        return {"input": drive, "ground": ground, "output": outputs.pop()}
