"""Read component references, engineering values and named rails for review."""

import re
from math import hypot, isfinite

from circuit2dsp.circuit_graph import SCALE, normalize_literal

PREFIXES = {
    "R": "resistor",
    "C": "capacitor",
    "L": "inductor",
    "D": "diode",
    "LED": "LED",
    "TR": "transistor",
    "Q": "transistor",
    "M": "MOSFET",
    "U": "IC",
    "IC": "IC",
    "OP": "op-amp",
    "VR": "potentiometer",
    "RV": "potentiometer",
    "POT": "potentiometer",
    "SW": "switch",
    "S": "switch",
    "SEL": "selector",
    "PB": "pushbutton",
    "CN": "connector",
    "J": "connector",
    "CON": "connector",
    "TP": "test point",
}
REF = re.compile(r"([A-Z]+)(\d{1,4}[A-Z]?)$")
PORT = re.compile(r"(?:IN|OUT|GND|AGND|DGND|VCC|VSS|VDD|VEE|VREF|VBAT|VA|BIAS|[+-]?\d+(?:\.\d+)?V)$")
MODEL = re.compile(r"(?:LM\d{3,4}|TL0[67]?[124]|NE553[24]|OPA\d+|MCP6\d+)[A-Z]*$")
UNITS = {"resistor": "r", "potentiometer": "vr", "capacitor": "c", "inductor": "l"}


def value_si(text, kind):
    if kind not in UNITS or len(text) > 24:
        return None
    token = text.replace(",", ".")
    if re.fullmatch(r"\d+(?:\.\d+)?M", token):
        return None  # Schematic shorthand and SPICE disagree about M.
    try:
        token = normalize_literal(token, UNITS[kind])
    except ValueError:
        # A nearby caption can belong to another component type.
        return None
    match = re.fullmatch(r"(\d+(?:\.\d+)?|\.\d+)(meg|[gkmunp]?)", token)
    if match:
        value = float(match[1]) * SCALE[match[2]]
        if isfinite(value) and value <= 1e12:
            return value
    return None


def center(box):
    a, b, c, d = box
    return (a + c) / 2, (b + d) / 2


def labels(words):
    parts, values, rails = [], [], []
    for word in words:
        text, box = word["text"], word["box"]
        token = text.upper()
        match = REF.fullmatch(token)
        if match and match[1] in PREFIXES:
            parts.append({"id": token, "kind": PREFIXES[match[1]], "box": box, "label_box": box})
        elif PORT.fullmatch(token):
            rails.append({"label": token, "box": box})
        elif (
            re.match(r"[.\d]", text)
            or MODEL.fullmatch(token)
            or token
            in {
                "SPST",
                "SPDT",
                "DPDT",
                "DPST",
                "3PDT",
                "ROTARY",
                "MOM",
                "PUSH",
                "NU",
                "DNP",
            }
            or re.match(r"(?:NE\d|BD\d|IRF\d|CD\d|PT\d|SN\d|BC\d|1N\d|TL\d|JRC\d)", token)
        ):
            values.append(word)
    if len(parts) > 400:
        raise ValueError("Too many references. Select a smaller drawing.")
    pairs = []
    for i, part in enumerate(parts):
        x, y = center(part["box"])
        height = max(2, min(part["box"][2] - part["box"][0], part["box"][3] - part["box"][1]))
        for j, word in enumerate(values):
            a, b = center(word["box"])
            dist = hypot(x - a, y - b) / height
            if dist > (6 if part["kind"] in ("potentiometer", "transistor") else 4):
                continue
            token = word["text"].upper()
            kind = part["kind"]
            reading = value_si(word["text"], kind)
            if kind in UNITS:
                if reading is None and token not in ("NU", "DNP"):
                    continue
                if kind in ("capacitor", "inductor") and reading is not None and reading >= 1:
                    continue
                if token.isdigit() and (kind == "potentiometer" or len(token) < 3 and token != "0"):
                    continue
            elif kind in ("selector", "switch", "pushbutton"):
                if token not in ("SPST", "SPDT", "DPDT", "DPST", "3PDT", "ROTARY", "MOM", "PUSH"):
                    continue
            elif kind in ("IC", "op-amp", "transistor", "diode", "MOSFET"):
                if not (
                    MODEL.fullmatch(token)
                    or re.match(r"(?:2S[ACKJ]|2N|1N|1SS|NE|BD|CD|IRF|PT|BC|SN|JRC|TL)\d+", token)
                ):
                    continue
            else:
                continue
            # Favour aligned captions above or below the symbol.
            align = min(abs(a - x), abs(b - y), abs(part["box"][0] - word["box"][0])) / height
            pairs.append((dist + align, i, j, reading))
    used = set()
    for _, i, j, reading in sorted(pairs):
        p = parts[i]
        if "text" in p or j in used:
            continue
        word = values[j]
        used.add(j)
        p.update(text=word["text"], value_box=word["box"])
        if reading is not None:
            p["value_si"] = reading
        if p["kind"] == "IC" and MODEL.fullmatch(p["text"].upper()):
            p["kind"] = "op-amp"
        if p["kind"] == "switch":
            if p["text"].upper() in ("SPDT", "DPDT", "ROTARY"):
                p["kind"] = "selector"
            elif p["text"].upper() in ("MOM", "PUSH"):
                p["kind"] = "pushbutton"
    return parts, rails


def associate(parts, shapes):
    """Attach compatible nearby references one-to-one. Retain unlabelled shapes."""
    choices = []
    for i, part in enumerate(parts):
        x, y = center(part["box"])
        for j, shape in enumerate(shapes):
            if part["kind"] != shape["kind"] and (part["kind"], shape["kind"]) not in {
                ("potentiometer", "resistor"),
                ("IC", "op-amp"),
                ("MOSFET", "transistor"),
                ("LED", "diode"),
                ("selector", "switch"),
                ("pushbutton", "switch"),
            }:
                continue
            a, b = center(shape["box"])
            span = max(shape["box"][2] - shape["box"][0], shape["box"][3] - shape["box"][1])
            distance = hypot(x - a, y - b)
            if distance < (4 if shape["kind"] in ("diode", "capacitor") else 2.4) * span:
                if "value_box" in part:
                    u, v = center(part["value_box"])
                    distance = (distance + hypot(a - u, b - v)) / 2
                choices.append((distance, i, j))
    used = set()
    for _, i, j in sorted(choices):
        part = parts[i]
        if j in used or "shape" in part:
            continue
        used.add(j)
        kind = part["kind"]
        part.update(shapes[j])
        if kind not in ("IC", "switch"):
            part["kind"] = kind
    parts.extend(s for j, s in enumerate(shapes) if j not in used)
    return parts
