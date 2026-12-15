"""Thin visible pen strokes and follow individual runs between branches."""

from collections import defaultdict
from itertools import pairwise
from math import hypot

import cv2
import numpy as np

# Neighbours start at north and proceed clockwise. A diagonal is a link only
# when neither orthogonal step reaches the same pixel through a corner.
KERNEL = np.array([[128, 1, 2], [64, 0, 4], [32, 16, 8]], np.float32)
OFFSETS = [(0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1)]


def tables():
    remove = np.zeros((2, 256), np.uint8)
    links = []
    for code in range(256):
        p = [(code >> k) & 1 for k in range(8)]
        links.append(
            [OFFSETS[k] for k in range(8) if p[k] and (not k % 2 or not (p[k - 1] or p[(k + 1) % 8]))]
        )
        # Guo-Hall thinning preserves sloping one-pixel paths.
        n, ne, e, se, s, sw, w, nw = p
        changes = sum(not p[i] and (p[(i + 1) % 8] or p[(i + 2) % 8]) for i in range(0, 8, 2))
        pairs = min(sum(p[i] or p[(i + side) % 8] for i in range(0, 8, 2)) for side in (-1, 1))
        if changes == 1 and 2 <= pairs <= 3:
            remove[0, code] = not ((s or sw or not nw) and w)
            remove[1, code] = not ((n or ne or not se) and e)
    return remove, links


REMOVE, LINKS = tables()


def neighbours(ink):
    return cv2.filter2D(ink, -1, KERNEL, borderType=cv2.BORDER_CONSTANT)


def paths(ink):
    skeleton = ink.copy()
    for _ in range(16):
        changed = False
        for lookup in REMOVE:
            erase = cv2.LUT(neighbours(skeleton), lookup) & skeleton
            if cv2.countNonZero(erase):
                skeleton -= erase
                changed = True
        if not changed:
            break
    if cv2.countNonZero(skeleton) > 40000:
        return None
    codes = neighbours(skeleton)
    ys, xs = np.nonzero(skeleton)
    edges = {}
    for x, y in zip(xs.tolist(), ys.tolist()):
        edges[x, y] = [(x + dx, y + dy) for dx, dy in LINKS[codes[y, x]]]
    nodes = {pt for pt, links in edges.items() if len(links) != 2}
    if len(nodes) > 3500:
        return None
    visited = set()
    strokes = []
    for root in sorted(nodes):
        for step in edges[root]:
            if (root, step) in visited:
                continue
            stroke = [root, step]
            while stroke[-1] not in nodes:
                a, b = edges[stroke[-1]]
                stroke.append(a if b == stroke[-2] else b)
            visited.add((stroke[-1], stroke[-2]))
            strokes.append(stroke)
    return strokes


def crossing_pairs(directions):
    """An undotted intersection must have exactly one pair of through paths."""
    matches = []
    for opposite in (1, 2, 3):
        a, b = (i for i in (1, 2, 3) if i != opposite)
        if directions[0] @ directions[opposite] < -0.8 and directions[a] @ directions[b] < -0.8:
            matches.append(((0, opposite), (a, b)))
    return matches[0] if len(matches) == 1 else None


def sketch_graph(ink, parts):
    """Separate devices from wires. Preserve open gaps and unmarked crossovers."""
    mask = ink.copy()
    for item in parts:
        if "shape" not in item:
            continue
        x, y, u, v = item["box"]
        mask[max(0, y - 3) : v + 4, max(0, x - 3) : u + 4] = 0
    strokes = paths(mask)
    if not strokes:
        return None
    distance = cv2.distanceTransform(mask, cv2.DIST_L2, 5)
    parents = list(range(len(strokes)))

    def root(i):
        while parents[i] != i:
            parents[i] = parents[parents[i]]
            i = parents[i]
        return i

    def join(i, j):
        parents[root(i)] = root(j)

    # Collapse neighbouring branch pixels into one junction, keeping each
    # outgoing arm separate until we know whether it is a crossing.
    nearby = defaultdict(list)
    for line in strokes:
        if len(line) <= 6:
            a, b = line[0], line[-1]
            nearby[a].append(b)
            nearby[b].append(a)
    cluster = {}
    for start in nearby:
        if start in cluster:
            continue
        pending = [start]
        while pending:
            pt = pending.pop()
            if pt not in cluster:
                cluster[pt] = start
                pending.extend(nearby[pt])
    branches = defaultdict(list)
    for i, line in enumerate(strokes):
        if len(line) <= 6:
            continue
        for start, end in (
            (line[0], line[min(14, len(line) - 1)]),
            (line[-1], line[-min(15, len(line))]),
        ):
            branches[cluster.get(start, start)].append((i, end))
    contacts = []
    uncertain = set()
    for (x, y), arms in branches.items():
        if len(arms) < 2 or len(arms) > 4:
            continue
        if len(arms) == 4:
            dirs = np.array([[a - x, b - y] for _, (a, b) in arms], float)
            dirs /= np.maximum(1, np.linalg.norm(dirs, axis=1))[:, None]
            widths = [distance[b, a] for _, (a, b) in arms]
            radius = distance[max(0, y - 3) : y + 4, max(0, x - 3) : x + 4].max()
            if radius < max(3.5, 1.8 * np.median(widths)):
                pairs = crossing_pairs(dirs)
                if pairs:
                    for i, j in pairs:
                        join(arms[i][0], arms[j][0])
                else:
                    uncertain.update(i for i, _ in arms)
                kind = "crossing" if pairs else "ambiguous crossing"
                contacts.append((arms, {"point": [x, y], "type": kind}))
                continue
        for i, _ in arms[1:]:
            join(arms[0][0], i)
        if len(arms) >= 3:
            contacts.append((arms, {"point": [x, y], "type": "junction"}))

    # Only include conductors large enough to be wires. Keep the entire path
    # for a bent lead even when a small spur divides it into multiple strokes.
    lengths = defaultdict(int)
    for i, line in enumerate(strokes):
        if len(line) > 6:
            lengths[root(i)] += len(line)
    names = {}
    wires = []
    ends = []
    for i, line in enumerate(strokes):
        if len(line) <= 6 or lengths[root(i)] < 15:
            continue
        name = names.setdefault(root(i), f"W{len(names) + 1}")
        poly = cv2.approxPolyDP(np.array(line, np.int32), 1.8, False).reshape(-1, 2).tolist()
        for a, b in pairwise(poly):
            wires.append({"line": a + b, "net": name})
        for edge, inside in [
            (line[0], line[min(10, len(line) - 1)]),
            (line[-1], line[-min(11, len(line))]),
        ]:
            if len(branches.get(cluster.get(edge, edge), [])) == 1:
                ends.append((edge, name, inside))
    if len(wires) > 1800 or len(ends) > 700:
        return None
    # Compare the observed endpoint to the edge of the component, allowing
    # for sloped leads and the width of the pen.
    # Keep the ink visible, but withhold pin assignments on every affected
    # wire even if it reaches another junction farther down the page.
    unresolved = {names.get(root(i)) for i in uncertain}
    occupied = set()
    for item in parts:
        if "shape" not in item:
            continue
        x, y, u, v = item["box"]
        left, top = max(0, x - 14), max(0, y - 14)
        _, local = cv2.connectedComponents(ink[top : v + 15, left : u + 15])
        body = set(np.unique(local[max(y - top, 0) : v - top + 1, max(x - left, 0) : u - left + 1])) - {
            0
        }
        for pin in item.get("pins", []):
            px, py = pin["point"]
            choices = []
            for j, ((a, b), name, _) in enumerate(ends):
                dist = hypot(px - a, py - b)
                if (
                    max(x - a, a - u, y - b, b - v) <= 13
                    and dist <= max(12, min(32, 0.44 * max(u - x, v - y)))
                    and local[b - top, a - left] in body
                ):
                    choices.append((dist, j, name))
            choices.sort()
            pin["net"] = None
            if choices and (len(choices) == 1 or choices[1][0] - choices[0][0] > 3):
                _, j, name = choices[0]
                if j not in occupied and name not in unresolved:
                    pin.update(net=name, point=list(ends[j][0]))
                    occupied.add(j)
    # Exclude isolated handwriting from the overlay and the OCR erase mask.
    active = {ends[j][1] for j in occupied}
    visible = {name for group, name in names.items() if name in active or lengths[group] >= 85}
    wires = [w for w in wires if w["net"] in visible]
    contacts = [mark for arms, mark in contacts if any(names.get(root(i)) in visible for i, _ in arms)]
    gaps = []
    for i, ((x, y), name, (u, v)) in enumerate(ends):
        if i in occupied or name not in visible:
            continue
        for j in range(i):
            (a, b), other, (c, d) = ends[j]
            width = hypot(x - a, y - b)
            if j in occupied or other not in visible or name == other or not 1 < width <= 16:
                continue
            if (x - u) * (a - x) + (y - v) * (b - y) > 0.9 * width * hypot(x - u, y - v) and (a - c) * (
                x - a
            ) + (b - d) * (y - b) > 0.9 * width * hypot(a - c, b - d):
                gaps.append({"point": [(x + a) / 2, (y + b) / 2], "width": round(width, 2)})
    return {"wires": wires, "contacts": contacts, "possible_gaps": gaps}
