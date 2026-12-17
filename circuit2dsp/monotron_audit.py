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


# C43 has a combined rating and value in the text extractor.
INSTRUMENT_PARTS = """C8 C9 R35 R36 R5 R8 C4 C12 R55 R41 R42 R56 C15 C20 R58 R61
R60 R47 R52 R51 R54 R57 R80 VR6A C18 C19 R67 R65 R78 R73 R71 C21 R59 R69 C17 C26
R79 C27 C23 C28 R74 R75 C24 C25 R82 R77 R76 C31 C29 R81 C30 C33 VR7A
C41 R87 R88 C45 R84 R85 C32 R89 C42 C43 C44 R64""".split()


def instrument_values(parts):
    """Check the reviewed contacts of the pinned Korg page before binding values."""
    by_id = {}
    for part in parts:
        if "id" in part:
            by_id.setdefault(part["id"], []).append(part)

    def unique(name):
        matches = by_id.get(name, [])
        if len(matches) != 1:
            raise ValueError(f"Ambiguous instrument symbol {name}.")
        return matches[0]

    def pins(name, count):
        contacts = [p["net"] for p in unique(name).get("pins", [])]
        if len(contacts) != count or not all(contacts) or len(set(contacts)) != count:
            raise ValueError(f"Unresolved instrument terminals at {name}.")
        return contacts

    def pair(name):
        return set(pins(name, 2))

    # Trace the feedback capacitor, both JFET buffers and the boost divider.
    # C4 is a value-only observation. Its leads are obscured by the rail labels.
    _, gate1, _ = pins("F1", 3)
    _, gate2, source2 = pins("F2", 3)
    inv, _, out = pins("IC2D", 3)
    if (pair("C8") != {inv,out} or gate1 not in pair("C9")
            or gate2 not in pins("Q4", 3) or source2 not in pair("R36")
            or len(pair("R35") & set(pins("Q8", 3))) != 1
            or len(pair("R5") & pair("R8")) != 1):
        raise ValueError("Review the oscillator or supply contacts.")

    # Two split labels lie outside the generic association radius. Resolve
    # their unlabelled symbols by contact evidence on this exact page only.
    summing, _, drive = pins("IC4D", 3)
    minus, sense, output = pins("IC4C", 3)
    input_net = pair("R55") - {summing}
    feedback = {minus, output}
    for name, nets in (("C12", input_net), ("R59", feedback)):
        label = unique(name)
        candidates = [
            item
            for item in parts
            if "id" not in item
            and item["kind"] == label["kind"]
            and nets <= {p["net"] for p in item.get("pins", [])}
        ]
        if len(candidates) != 1 or label.get("pins"):
            raise ValueError(f"Check the separate label and symbol for {name}.")
        by_id[name] = [{**label, "pins": candidates[0]["pins"]}]

    clamps = [
        [p["net"] for p in part.get("pins", [])]
        for part in parts
        if part["kind"] == "diode" and {p["net"] for p in part.get("pins", [])} == feedback
    ]
    if sorted(clamps) != sorted([[minus, output], [output, minus]]):
        raise ValueError("Check the two opposing IC4C feedback diodes.")

    # The reviewed package runs down the left side then up the right.
    chip = unique("IC5")
    contacts = chip.get("pins", [])
    if chip.get("text") != "PT2399" or [p.get("role") for p in contacts] != [
        str(i) for i in range(1, 17)
    ]:
        raise ValueError("Check the PT2399 pin order.")
    nets = {i: pin["net"] for i, pin in enumerate(contacts, 1)}
    if (
        not all(nets.values())
        or len(set(nets.values())) != 15
        or nets[3] != nets[4]
        or pair("C23") != {nets[9], nets[10]}
        or pair("C28") != {nets[11], nets[12]}
        or pair("C25") != {nets[15], nets[16]}
        or pair("C29") != {nets[13], nets[14]}
        or nets[6] not in pair("R80")
        or nets[3] not in pair("VR6A")
        or pair("R80") - {nets[6]} != pair("VR6A") - {nets[3]}
        or pair("R80") & pair("VR6A") & set(nets.values())
    ):
        raise ValueError("Check PT2399 grounds, timing resistor and capacitor pairs.")
    # Follow the supply link, reference bypass and two converter capacitors
    # independently. Pin 5 is the clock output, not a supply contact.
    if (
        pair("C34") != {nets[1], nets[3]}
        or pair("C38") != pair("C34")
        or pair("R83") & set(nets.values()) != {nets[1]}
        or pair("C35") != {nets[2], nets[3]}
        or pair("C36") != {nets[7], nets[3]}
        or pair("C37") != {nets[8], nets[3]}
    ):
        raise ValueError("Check PT2399 supply, reference and converter contacts.")
    for number, group in (
        (12, ("R82",)),
        (13, ("R77",)),
        (14, ("R76", "R81")),
        (15, ("R75",)),
        (16, ("R74",)),
    ):
        if any(nets[number] not in pair(name) for name in group):
            raise ValueError(f"Check PT2399 pin {number}.")

    drain, gate, source = pins("F3", 3)
    if (
        unique("F3").get("text") != "2SK433"
        or [p.get("role") for p in unique("F3")["pins"]] != ["drain", "gate", "source"]
        or source != sense
        or source not in pair("R67")
        or gate not in pair("C19")
        or drain in pair("R67") | pair("C19")
        or gate in pair("R67")
    ):
        raise ValueError("Check the F3 gate and loaded source follower.")
    minus_a, _, output_a = pins("IC4A", 3)
    if pair("R54") != {minus_a, output_a} or minus_a not in pair("R57"):
        raise ValueError("Check the IC4A cutoff amplifier.")
    q12 = pins("Q12", 3)
    q13 = pins("Q13", 3)
    bias = [p["net"] for p in unique("Q11").get("pins", [])]
    if (
        q12[0] != drive
        or q12[2] != q13[0]
        or q12[1] != q13[1]
        or len(bias) != 3
        or not all(bias)
        or bias[:2] != [q12[1], q12[1]]
        or bias[2] in {drive, q12[1], q12[2], sense}
        or bias[0] not in pair("R60")
        or bias[2] not in pair("R47")
        or pair("R51") != {bias[2], output_a}
        or bias[2] not in pair("R52")
        or q13[2] != gate
        or len({drive, q12[1], q12[2], sense, gate, drain}) != 6
        or any(unique(q).get("text") != "2SC4617" for q in ("Q11", "Q12", "Q13"))
    ):
        raise ValueError("Check Q11 bias and the Q12/Q13 filter contacts.")

    for net, group in (
        (summing, ("R55", "C15", "R58", "R61")),
        (drive, ("R61",)),
        (q12[2], ("C18",)),
        (minus, ("R69", "R59")),
        (output, ("C26", "R59")),
    ):
        if any(net not in pair(name) for name in group):
            raise ValueError(f"Check the instrument junction at {group}.")

    # Each row describes a single junction. Distinct rows must stay distinct.
    junctions = {summing, drive, q12[1], q12[2], sense, gate, drain, minus, output}
    for group in (
        ("R41", "R42", "R56", "C15"),
        ("C18", "R65", "R71", "R73"),
        ("R78", "R73", "C21"),
        ("R71", "C21"),
        ("C27", "C24", "R74", "R75"),
        ("R74", "C25"),
        ("R75", "C25"),
        ("R82", "C31", "R77", "R76"),
        ("R77", "C29"),
        ("R76", "C29", "R81"),
        ("R81", "C30", "C33"),
        ("C33", "VR7A"),
        ("C30", "VR7A"),
    ):
        shared = set.intersection(*(pair(name) for name in group))
        if len(shared) != 1 or shared & junctions:
            raise ValueError(f"Check the instrument junction at {group}.")
        junctions.update(shared)

    for chain in (
        ("C12", "R55", "R61"),
        ("C20", "R58", "R61"),
        ("C17", "R69", "R59", "C26", "R78", "R73"),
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
    values = {name: unique(name).get("value_si") for name in INSTRUMENT_PARTS if name != "C43"}
    for name, value in values.items():
        if type(value) not in (int, float) or not 0 < value < float("inf"):
            raise ValueError(f"Check the instrument value for {name}.")
    return values
