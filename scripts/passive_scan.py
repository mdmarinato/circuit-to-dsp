"""Suggest a bounded passive filter from sampled ink, without operator coordinates."""
import re

import cv2
import numpy as np
from PIL import Image

from circuit2dsp.converter import analyze_netlist
from scripts.raster_rc_geometry import locate_symbols
from scripts.raster_wire_paths import OrthogonalTrace
from scripts.review_raster_rc import (align_image, attach_review_draft, check_span,
                                      horizontal_pin_pair, is_standard_rc_body, read_fields,
                                      crosscheck_unconfirmed_values, recover_clipped_suffix,
                                      field_options, has_decimal_ink, read_field)


def prepare(image):
    """Correct broad illumination gradients and estimate a small page rotation."""
    values = np.asarray(image)
    # Estimate the paper brightness. Never close gaps in the wire mask itself.
    paper = cv2.dilate(values, np.ones((25, 25), np.uint8))
    if np.percentile(paper, 95) - float(np.percentile(paper, 5)) > 35:
        values = cv2.divide(values, np.maximum(paper, 48), scale=255)
        image = Image.fromarray(values)
    mask = (values < 180).astype(np.uint8)
    if mask.mean() > .15 or mask.sum() < 100:
        raise ValueError("Choose a clear cropped filter drawing.")
    lines = cv2.HoughLinesP(mask, 1, np.pi/720, 25, minLineLength=34, maxLineGap=2)
    if lines is None or not lines.size:
        return image, None
    segments = lines.reshape(-1, 4).astype(float)
    slopes = np.degrees(np.arctan2(segments[:, 3]-segments[:, 1], segments[:, 2]-segments[:, 0]))
    angle = float(np.median((slopes + 45) % 90 - 45))
    if abs(angle) < .4:
        return image, None
    if abs(angle) > 9:
        raise ValueError("Rotate the drawing closer to horizontal before tracing.")
    center = [image.width // 2, image.height // 2]
    # Refine the estimate using horizontal and vertical alignment of sampled pixels.
    ys, xs = np.nonzero(mask)
    step = max(1, len(xs) // 30000)
    xs, ys = xs[::step]-center[0], ys[::step]-center[1]

    def score(degrees):
        theta = np.radians(degrees)
        c, s = np.cos(theta), np.sin(theta)
        return sum(np.square(np.bincount(np.rint(axis).astype(int) + 3600)).sum()
                   for axis in (xs*c + ys*s, ys*c - xs*s))
    angle = max((round(angle + i/10, 2) for i in range(-12, 13)), key=score)
    if abs(angle) < .4 or score(angle) <= score(0)*1.03:
        return image, None
    return align_image(image, angle, center), {"angle": angle, "center": center}


def runs(mask, minimum=11):
    kernel = np.ones((1, minimum), np.uint8)
    strokes = cv2.morphologyEx(mask.astype(np.uint8), cv2.MORPH_OPEN, kernel)
    _, _, stats, _ = cv2.connectedComponentsWithStats(strokes)
    return [(int(x), int(x+w-1), int(y+h//2)) for x, y, w, h, _ in stats[1:] if h <= 7]


def coils(ink):
    """Horizontal inductors with four raised turns between collinear leads."""
    lines = runs(ink)
    if len(lines) > 200:
        raise ValueError("Too many strokes to identify a single coil.")
    for _, left, y in lines:
        if y < 7:
            continue
        for right, _, row in lines:
            if abs(row-y) > 1 or not 24 <= right-left <= 38:
                continue
            arc = ink[y-6:y+2, left:right+1]
            # Four separate lobes above the baseline and three returns toward it.
            profile = arc[5:].any(axis=0).astype(int)
            tips = np.flatnonzero(np.diff(np.r_[0, profile]) == 1)
            if (len(tips) == 5 and np.all((np.diff(tips) >= 4) & (np.diff(tips) <= 10))
                    and arc.any(axis=0).all() and arc[5:].any(axis=0).mean() < .72):
                yield {"kind": "L", "box": [left, y-5, right+1, y+5]}


def detect(image):
    pixels = np.asarray(image)
    ink = pixels < 190
    bodies = [{"kind": k, "box": [x, y, x+w, y+h]}
              for k, (x, y, w, h) in locate_symbols(pixels, 144) if is_standard_rc_body(w, h)]
    if not 2 <= len(bodies) <= 4:
        raise ValueError("Could not isolate one RC, RC ladder or series RLC drawing.")
    xs, ys, rights, bottoms = zip(*(b["box"] for b in bodies))
    left, top = max(0, min(xs)-165), max(0, min(ys)-150)
    right, bottom = min(image.width, max(rights)+175), min(image.height, max(bottoms)+140)
    if right-left > 900 or bottom-top > 650:
        raise ValueError("Crop the image to one filter before tracing.")
    if len(bodies) == 2:
        for coil in coils(ink[top:bottom, left:right]):
            x, y, u, v = coil["box"]
            bodies.append({"kind": "L", "box": [x+left, y+top, u+left, v+top]})
    series = sorted([b for b in bodies if horizontal_pin_pair(b)], key=lambda b: b["box"][0])
    shunts = sorted([b for b in bodies if not horizontal_pin_pair(b)], key=lambda b: b["box"][0])
    layout = tuple("".join(p["kind"] for p in group) for group in (series, shunts))
    if layout not in {("R", "C"), ("C", "R"), ("RR", "CC"), ("RL", "C"), ("LR", "C")}:
        raise ValueError("Use horizontal series elements and vertical shunts in a supported filter.")
    return [left, top, right, bottom], series, shunts


def straighten(mask):
    # Project each continuous run onto its centerline. Never join separate runs.
    result = np.zeros_like(mask)
    for first, last, y in runs(mask, 15):
        result[y, first:last+1] = True
    return result


def endpoints(tracer):
    """Find exposed leads. Ignore corners, branches and component terminals."""
    ends = []
    for mask, other in ((tracer.horizontal, tracer.vertical), (tracer.vertical.T, tracer.horizontal.T)):
        for a, b, y in runs(mask, 15):
            for x in (a, b):
                if other[max(0,y-4):y+5, max(0,x-4):x+5].any():
                    continue
                u, v = (x, y) if mask is tracer.horizontal else (y, x)
                ends.append([u+tracer.origin[0], v+tracer.origin[1]])
    return ends


def lead(ink, trace, body, side):
    x0, y0, x1, y1 = body["box"]
    h = horizontal_pin_pair(body)
    along = ((x0, x1) if h else (y0, y1))[side]
    cross = (y0+y1)//2 if h else (x0+x1)//2
    step = 1 if side else -1
    band = ink if h else ink.T
    if along < 8 or along+8 >= band.shape[1]:
        raise ValueError("A component lead is outside the drawing.")
    for shift in (0, -1, 1, -2, 2):
        row = cross + shift
        if 0 <= row < len(band) and band[row, along+step*np.arange(1, 8)].all():
            point = [along+step*4, row] if h else [row, along+step*4]
            axis = trace.horizontal if h else trace.vertical
            if axis[point[1]-trace.origin[1], point[0]-trace.origin[0]]:
                return point
    raise ValueError("A component lead is interrupted.")


def geometry(image):
    region, series, shunts = detect(image)
    parts = series + shunts
    ink = np.asarray(image) < 190
    trace = OrthogonalTrace(ink, region, parts, detect_dots=True)
    trace.horizontal = straighten(trace.horizontal)
    trace.vertical = straighten(trace.vertical.T).T
    terminals = [[lead(ink, trace, part, side) for side in (0, 1)] for part in parts]
    free = [p for p in endpoints(trace)
            if all(max(abs(p[0]-x), abs(p[1]-y)) > 5 for pair in terminals for x, y in pair)]
    if len(free) != 3:
        raise ValueError("Expected three exposed ports. Check for gaps, branches or extra symbols.")
    ground = max(free, key=lambda p: p[1])
    start, end = sorted((point for point in free if point != ground), key=lambda p: p[0])
    if start[0] >= terminals[0][0][0] or ground[1] <= max(b["box"][3] for b in shunts):
        raise ValueError("Ambiguous signal direction or ground. Check the terminal locations.")
    anchors = {"in": start, "out": end, "0": ground}
    if len(series) == 2:
        x, y = terminals[0][1]
        anchors["stage"] = [x+6, y]
    expected = [["in", "out"], ["out", "0"]]
    if len(series) == 2:
        expected = [["in", "stage"], ["stage", "out"]]
        if len(shunts) == 2:
            expected.append(["stage", "0"])
        expected.append(["out", "0"])
    for part, pair, nets in zip(parts, terminals, expected, strict=True):
        part["pins"] = []
        for point, net in zip(pair, nets):
            paths = trace.paths(point, horizontal_pin_pair(part), anchors)
            if set(paths) != {net}:
                raise ValueError("Open or shorted wire. Check junctions, ports and component leads.")
            path = paths[net]
            for a, b in zip(path, path[1:]):
                check_span(ink, a, b, net)
            part["pins"].append({"point": point, "gap_samples": 0,
                                 "candidate_paths": [{"net": net, "path": path}]})
    return {"symbol_region": region, "net_anchors": anchors, "components": parts}


def corroborate_tight_values(image, report):
    """Confirm a rejected complete token with separate, tight value crops.

    Keep the preflight readings (including conflicting tokens). No character
    insertion, nominal value guessing, or changes to the wire trace.
    """
    if report.get("deskew") or any(
            len(pin["candidate_paths"]) != 1
            for part in report["components"] for pin in part["pins"]):
        return
    for part in report["components"]:
        reference, value = (part["fields"][field] for field in ("id", "value"))
        if reference["candidate"] is None or value["candidate"] is not None:
            continue
        pattern, alphabet = field_options(part["kind"], "value")
        if horizontal_pin_pair(part):
            # A stacked quarter-turn value alongside a confirmed designator.
            sources = {(tuple(r["box"]),r["rotation"],r["raw"].replace("K","k"))
                       for r in value["readings"] if r.get("rotation") in (90,270)
                       and "pass" not in r and pattern.fullmatch(r["raw"].replace("K","k"))}
            if len(sources)!=1:
                continue
            (x,y,u,v), angle, token = next(iter(sources))
            crops = [((x+1,y+1,u,v),7,3),((x+1,y+1,u,v),8,3),
                     ((x,y,u+1,v+1),7,3),((x,y,u+1,v+1),7,5)]
        else:
            # Two preview-grid readings concurred; the initial loose crop
            # disagreed. Re-segment with two shifted, shorter word crops.
            confirmations = {}
            for r in value["readings"]:
                if r.get("pass")=="native_value" and r.get("candidate") and not r.get("rotation"):
                    key=(tuple(r["box"]),r["candidate"])
                    confirmations.setdefault(key,set()).add(r["scale"])
            sources = [key for key,scales in confirmations.items() if len(scales)>=2]
            if len(sources)!=1:
                continue
            (x,y,u,v), token = sources[0]
            angle=0
            crops = [((x+k,y+2,u+1,v-1),7,scale) for k in (1,2) for scale in (3,5)]
        if not re.fullmatch(r"(?:0\.[0-9]+|[1-9][0-9]*(?:\.[0-9]+)?)(?:meg|[kmunp])",token):
            continue
        checks=[]
        for box, psm, scale in crops:
            left, top, right, bottom=box
            if not 0 <= left < right <= image.width or not 0 <= top < bottom <= image.height:
                break
            if "." not in token and has_decimal_ink(image,box,angle,isolated=True):
                break
            reading=read_field(image,box,pattern,alphabet,rotation=angle,scale=scale,psm=psm)
            value["readings"].append({"box":list(box),"rotation":angle,"scale":scale,
                                      "psm":psm,"pass":"tight_value_geometry",**reading})
            checks.append(reading["candidate"])
        if checks==[token]*len(crops):
            value["candidate"]=token


def withhold_conflicting_partial_refs(image, report):
    """Do not prefill a low-evidence rotated reference in a partial draft."""
    for part in report["components"]:
        reference, value = (part["fields"][field] for field in ("id", "value"))
        candidate = reference["candidate"]
        if not candidate or value["candidate"] is not None:
            continue
        matching = [r for r in reference["readings"] if r.get("candidate")==candidate]
        if len(matching)!=1 or matching[0].get("rotation") not in (90,270):
            continue
        (x,y,w,h), rotation = matching[0]["box"], matching[0]["rotation"]
        alternatives=set()
        for box in ((x,y,w,h),(x+1,y,w,h)):
            for scale in (3,5):
                reading=read_field(image,box,*field_options(part["kind"],"id"),
                                   rotation=rotation,scale=scale)
                reference["readings"].append({"box":list(box),"rotation":rotation,
                                               "scale":scale,"pass":"partial_ref_check",**reading})
                if reading["candidate"]:
                    alternatives.add(reading["candidate"])
        if alternatives-{candidate}:
            reference["candidate"]=None


def propose(image, digest):
    image, alignment = prepare(image)
    report = geometry(image)
    report.update(pdf_sha256=digest, image_size=list(image.size), status="needs_review", automatic=True)
    if alignment:
        report["deskew"] = alignment
    for part in report["components"]:
        x, y, u, v = part["box"]
        dx, dy = (22, 0) if horizontal_pin_pair(part) else (0, 22)
        points = [[(x+u)//2 + sign*dx, (y+v)//2 + sign*dy] for sign in (-1, 1)]
        fields = read_fields(image, {"components": [{"pins": [{"path": [p]} for p in points]}]},
                             kind=part["kind"])[0]
        part["fields"] = fields
    crosscheck_unconfirmed_values(image, {"components": report["components"]})
    recover_clipped_suffix(image, report["components"])
    corroborate_tight_values(image, report)
    withhold_conflicting_partial_refs(image, report)
    attach_review_draft(report)
    if "draft_review" in report:
        report["draft_review"]["automatic"] = True
    return report


def export_review(image, packet):
    """Reconstruct the graph from the upload before accepting edited labels."""
    if packet.get("confirmed") is not True:
        raise ValueError("Confirm the proposed components and paths before exporting.")
    parts = geometry(prepare(image)[0])["components"]
    edited = packet["components"]
    if len(edited) != len(parts):
        raise ValueError("The number of components has changed.")
    lines = []
    for body, part in zip(parts, edited):
        pins = [pin["candidate_paths"][0] for pin in body["pins"]]
        if pins != part["pins"] or not re.fullmatch(body["kind"]+r"[0-9]+", part["id"]):
            raise ValueError("Component type or wiring does not match the drawing.")
        if not re.fullmatch(r"\d+(?:\.\d+)?(?:meg|[kmunp])?", part["value"]):
            raise ValueError("Review the component value and unit.")
        lines.append(" ".join([part["id"], *(pin["net"] for pin in pins), part["value"]]))
    netlist = "\n".join(lines) + "\n"
    return netlist, analyze_netlist(netlist.encode())["source"]
