"""Audit the annotated passive branch on page 1 of the locally prepared schematic."""

import json
from pathlib import Path

import pdfplumber

from circuit2dsp.circuit_graph import parse_netlist


ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "fixtures/monotron/r71-c21.json"
TOLERANCE = 0.08


def touches(point, segment):
    x, y = point
    (x0, y0), (x1, y1) = segment
    return (x0 - TOLERANCE <= x <= x1 + TOLERANCE
            and y0 - TOLERANCE <= y <= y1 + TOLERANCE)


def wire_segments(page, bounds):
    left, top, right, bottom = bounds
    for edge in page.edges:
        x0, y0, x1, y1 = (edge[k] for k in ("x0", "top", "x1", "bottom"))
        if edge["object_type"] == "rect_edge":
            continue
        width, height = x1 - x0, y1 - y0
        if (left <= x0 <= x1 <= right and top <= y0 <= y1 <= bottom
                and min(width, height) < TOLERANCE and max(width, height) >= 1):
            yield (x0, y0), (x1, y1)


def connected_groups(segments):
    groups = []
    for segment in segments:
        merged = [segment]
        remaining = []
        for group in groups:
            if any(any(touches(point, other) for point in segment)
                   or any(touches(point, segment) for point in other) for other in group):
                merged.extend(group)
            else:
                remaining.append(group)
        groups = [*remaining, merged]
    return groups


def audit_monotron(open_wire=False):
    fixture = json.loads(FIXTURE.read_text())
    with pdfplumber.open(ROOT / fixture["source"]) as pdf:
        segments = list(wire_segments(pdf.pages[fixture["page"] - 1], fixture["wire_window"]))

    if open_wire:
        gap = fixture["open_wire"]
        kept = [wire for wire in segments if not all(touches(point, wire) for point in gap)]
        if len(segments) - len(kept) != 1:
            raise ValueError("The annotated open-wire segment could not be isolated.")
        segments = kept
    groups = connected_groups(segments)

    def locate(point):
        matches = [index for index, group in enumerate(groups)
                   if any(touches(point, wire) for wire in group)]
        return matches[0] if len(matches) == 1 else None

    terminals = []
    expected_groups = {name: locate(point) for name, point in fixture["junctions"].items()}
    for name, component in fixture["components"].items():
        for side, pin in component["pins"].items():
            group = locate(pin["point"])
            terminals.append(dict(component=name, side=side, point=pin["point"],
                                  expected=pin["node"], group=group))
    for pin in terminals:
        peers = [other for other in terminals if other is not pin]
        group = pin["group"]
        if group is None:
            pin["status"] = "pending"
        elif (pin["expected"] in expected_groups and expected_groups[pin["expected"]] != group
              or any(other["group"] == group and other["expected"] != pin["expected"] for other in peers)):
            pin["status"] = "mismatch"
        elif any(other["expected"] == pin["expected"] and other["group"] != group for other in peers):
            pin["status"] = "open"
        else:
            pin["status"] = "verified"

    graph = None
    netlist = None
    if all(pin["status"] == "verified" for pin in terminals):
        lines = []
        for name, component in fixture["components"].items():
            left, right = (pin["expected"] for pin in terminals if pin["component"] == name)
            lines.append(f"{name} {left} {right} {component['value']}")
        lines.append(f"RLOAD out 0 {fixture['test_load']}")
        graph = parse_netlist("\n".join(lines))
        for part in graph["components"]:
            audited_pins = [pin for pin in terminals if pin["component"].lower() == part["id"]]
            if audited_pins:
                part["origin"] = {"kind": "pdf_annotation", "page": fixture["page"]}
                for pin, audited in zip(part["pins"], audited_pins):
                    pin["point"] = audited["point"]
            else:
                part["origin"] = {"kind": "test_fixture"}
        netlist = "\n".join([".netlist", *lines, ".end"])
    return dict(
        page=fixture["page"],
        source=fixture["source"],
        crop=fixture["crop"],
        terminals=terminals,
        graph=graph,
        netlist=netlist,
        test_load=fixture["test_load"],
    )


def instrument_values(parts):
    """Cross-check passive contacts of the pinned Korg instrument before binding values."""
    by_id = {}
    for part in parts:
        if "id" in part:
            by_id.setdefault(part["id"], []).append(part)

    def pair(name):
        matches = by_id.get(name, [])
        if len(matches) != 1 or len(matches[0].get("pins", [])) != 2:
            raise ValueError(f"Ambiguous instrument symbol {name}.")
        nets = {p["net"] for p in matches[0]["pins"]}
        if None in nets or len(nets) != 2:
            raise ValueError(f"Unresolved instrument terminals at {name}.")
        return nets

    for chain in (
        ("R55", "C15"),
        ("R79", "C27", "R75", "C25"),
        ("C41", "R87", "R88", "C44", "R63", "R64"),
        ("C32", "R84", "R85", "C40", "R89", "C43", "R86"),
    ):
        seen = set()
        for a, b in zip(chain, chain[1:]):
            join = pair(a) & pair(b)
            if len(join) != 1 or seen & join:
                raise ValueError(f"Check the instrument connection from {a} to {b}.")
            seen.update(join)
    for r, c in (("R88", "C45"), ("R89", "C42")):
        if pair(r) != pair(c):
            raise ValueError(f"Check the parallel feedback pair {r} and {c}.")
    values = {
        name: by_id[name][0].get("value_si")
        for name in (
            "C15",
            "R55",
            "R79",
            "C27",
            "R75",
            "C25",
            "C41",
            "R87",
            "R88",
            "C45",
            "R84",
            "R85",
            "C32",
            "R89",
            "C42",
            "C44",
            "R64",
        )
    }
    for name, value in values.items():
        if type(value) not in (int, float) or not 0 < value < float("inf"):
            raise ValueError(f"Check the instrument value for {name}.")
    return values
