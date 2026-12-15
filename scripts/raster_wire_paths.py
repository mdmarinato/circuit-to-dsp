"""Trace orthogonal wire detours on a bounded raster region."""

from collections import deque
from itertools import combinations

import cv2
import numpy as np


def joined_anchors(ink, bodies, anchors):
    """Flag different nets connected by visible ink outside the component bodies."""
    wire_ink = ink.astype(np.uint8)
    for body in bodies:
        left, top, right, bottom = body["box"]
        wire_ink[top:bottom + 1, left:right + 1] = 0
    _, labels = cv2.connectedComponents(wire_ink, connectivity=4)
    islands = {}
    for name, (x, y) in anchors.items():
        # Span validation allows one pixel across the trace axis.
        samples = (labels[y, max(0, x - 1):x + 2], labels[max(0, y - 1):y + 2, x])
        islands[name] = set(np.concatenate(samples)) - {0}
    return [[first, second] for first, second in combinations(sorted(anchors), 2)
            if islands[first] & islands[second]]


class OrthogonalTrace:
    """Walk straight runs and suppress turns at ambiguous four-arm crossings."""

    def __init__(self, ink, region, bodies, *, detect_dots=False):
        left, top, right, bottom = region
        self.origin = left, top
        pixels = ink[top:bottom, left:right].astype(np.uint8)
        for body in bodies:
            x0, y0, x1, y1 = body["box"]
            pixels[max(0, y0 - top - 1):y1 - top + 1, max(0, x0 - left - 1):x1 - left + 1] = 0

        kernel = np.ones((1, 5), np.uint8)
        self.horizontal = cv2.morphologyEx(pixels, cv2.MORPH_OPEN, kernel).astype(bool)
        self.vertical = cv2.morphologyEx(pixels, cv2.MORPH_OPEN, kernel.T).astype(bool)
        crossing = np.zeros_like(pixels)
        arm = 7 if detect_dots else 4
        offset = 2 * arm
        crossing[arm:-arm, arm:-arm] = (
            self.horizontal[arm:-arm, :-offset] & self.horizontal[arm:-arm, offset:] &
            self.vertical[:-offset, arm:-arm] & self.vertical[offset:, arm:-arm]
        )
        if detect_dots:
            # A solid junction fills the quadrants outside the two thin strokes.
            solid = cv2.erode(pixels, np.ones((5, 5), np.uint8))
            crossing[cv2.dilate(solid, np.ones((7, 7), np.uint8)) > 0] = 0
        self.crossing = cv2.dilate(crossing, np.ones((5, 5), np.uint8)).astype(bool)
        self.height, self.width = pixels.shape

    def paths(self, start, axis, anchors):
        left, top = self.origin
        start = start[0] - left, start[1] - top
        endpoints = {(x - left, y - top): net for net, (x, y) in anchors.items()}
        first = (*start, axis)
        previous = {first: None}
        queue = deque([first])
        found = {}
        while queue:
            state = x, y, axis = queue.popleft()
            net = endpoints.get((x, y))
            if net is not None and (x, y) != start and net not in found:
                found[net] = self.polyline(state, previous)
            for horizontal, mask in ((True, self.horizontal), (False, self.vertical)):
                prior_mask = self.horizontal if axis else self.vertical
                if horizontal != axis and (self.crossing[y, x] or not prior_mask[y, x]):
                    continue
                if not mask[y, x]:
                    continue
                for step in (-1, 1):
                    nx, ny = (x + step, y) if horizontal else (x, y + step)
                    neighbor = (nx, ny, horizontal)
                    if (0 <= nx < self.width and 0 <= ny < self.height and mask[ny, nx]
                            and neighbor not in previous):
                        previous[neighbor] = state
                        queue.append(neighbor)
        return found

    def polyline(self, state, previous):
        left, top = self.origin
        points = [[state[0] + left, state[1] + top]]
        while (parent := previous[state]) is not None:
            if parent[2] != state[2] and previous[parent] is not None:
                points.append([parent[0] + left, parent[1] + top])
            state = parent
        points.append([state[0] + left, state[1] + top])
        return list(reversed(points))
