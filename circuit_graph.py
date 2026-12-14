"""Shared graph for the supported linear netlist components."""

import math
import re


SCALE = {"": 1, "g": 1e9, "meg": 1e6, "k": 1e3, "m": 1e-3,
         "u": 1e-6, "n": 1e-9, "p": 1e-12}
DESIGNATOR = re.compile(r"(vr|[rclo])[a-z0-9_]+")
NODE = re.compile(r"[a-z0-9_]+")
NETLIST_BLOCK = re.compile(
    r"^[^\S\n]*\.netlist[^\S\n]*\n([\s\S]*?)^[^\S\n]*\.end[^\S\n]*$", re.I | re.M
)


MARKDOWN_FENCE = re.compile(
    r"^ {0,3}(`{3,}|~{3,})[ \t]*([\w-]*)[^\n]*\n([\s\S]*?)^ {0,3}\1[`~]*[ \t]*$",
    re.M,
)


def parse_text_netlist(text, *, markdown=False):
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    if markdown:
        blocks = [block for block in MARKDOWN_FENCE.finditer(text)
                  if block[2].lower() in {"spice", "netlist", "cir", "net"}]
        if len(blocks) > 1 or (blocks and NETLIST_BLOCK.search(
            text[:blocks[0].start()] + text[blocks[0].end():]
        )):
            raise ValueError("Use one netlist block in the Markdown file.")
        if blocks:
            return parse_netlist(blocks[0][3], first_line=1 + text.count("\n", 0, blocks[0].start(3)))
        if not NETLIST_BLOCK.search(text):
            raise ValueError("Markdown needs one spice or netlist code block, or a .netlist … .end block.")
    return parse_netlist(text)


def parse_netlist(text, *, page=None, first_line=1, vector_origins=None):
    """Normalize connectivity, keeping PDF coordinates or text line provenance."""
    blocks = list(NETLIST_BLOCK.finditer(text))
    if len(blocks) > 1:
        raise ValueError("Use one netlist block.")
    if blocks:
        first_line += text.count("\n", 0, blocks[0].start(1))
        text = blocks[0][1]
    components = []
    known = set()
    for line_number, line in enumerate(text.lower().splitlines(), first_line):
        fields = line.split()
        if not fields or fields[0].startswith(("*", ".")):
            continue
        match = DESIGNATOR.fullmatch(fields[0])
        if not match or len(fields) != 4:
            raise ValueError(f"Invalid netlist component on line {line_number}.")
        name = fields[0]
        kind = match[1]
        node_fields = fields[1:] if kind == "o" else fields[1:3]
        if name in known or not all(NODE.fullmatch(node) for node in node_fields):
            raise ValueError(f"Duplicate component or invalid node on line {line_number}.")
        known.add(name)
        nodes = ["0" if node == "gnd" else node for node in node_fields]
        if kind != "o" and nodes[0] == nodes[1]:
            raise ValueError(f"{name.upper()} has both ends on one node.")
        literal = None
        magnitude = None
        if kind != "o":
            literal = fields[3]
            value = re.fullmatch(r"(\d+(?:\.\d*)?|\.\d+)(meg|[gkmunp]?)", literal)
            if value:
                magnitude = float(value[1]) * SCALE[value[2]]
            if magnitude is None or not math.isfinite(magnitude) or magnitude <= 0:
                raise ValueError("Component values must be finite and positive.")

        origin = {"kind": "pdf_text" if page is not None else "text", "line": line_number}
        if page is not None:
            origin["page"] = page
        pins = [{"role": role, "node": node}
                for role, node in zip(("out", "minus", "plus") if kind == "o" else ("1", "2"), nodes)]
        if vector_origins is not None:
            evidence = vector_origins[name]
            origin = {"kind": "pdf_vector", "page": page, "label": evidence["label"]}
            for pin, point in zip(pins, evidence["terminals"]):
                pin["point"] = point
        components.append({"id": name, "kind": kind, "pins": pins,
                           "value": magnitude, "literal": literal, "origin": origin})
    if not components:
        raise ValueError("No components found.")
    return {"version": 1, "components": components,
            "nodes": sorted({pin["node"] for component in components for pin in component["pins"]})}


def component_statement(component):
    fields = [component["id"], *(pin["node"] for pin in component["pins"])]
    if component["literal"] is not None:
        fields.append(component["literal"])
    return " ".join(fields)


def to_netlist(graph):
    return "\n".join([".netlist", *(component_statement(part) for part in graph["components"]), ".end"])
