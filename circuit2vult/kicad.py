"""Read single-sheet KiCad connectivity without inferring pins from drawing geometry."""

from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from xml.etree import ElementTree

from circuit2dsp.circuit_graph import parse_netlist
from circuit2dsp.diodes import MODELS


# A generic diode needs a named junction model. More specific symbols must agree with it.
DIODE_MODELS = {"D": MODELS.keys(), "D_Schottky": {"dschottky"}, "LED": {"dred"}}


def export_xml(data):
    """Run KiCad on the exact bytes hashed for the conversion report."""
    if re.search(rb"\(sheet\s", data):
        raise ValueError("Only single-sheet KiCad schematics are supported.")
    with TemporaryDirectory() as tmp:
        source = Path(tmp) / "input.kicad_sch"
        source.write_bytes(data)
        try:
            subprocess.run(
                ["kicad-cli", "sch", "export", "netlist", "--format", "kicadxml",
                 "-o", "circuit.xml", source.name],
                cwd=tmp, capture_output=True, check=True, timeout=30,
            )
        except FileNotFoundError as exc:
            raise ValueError("Install kicad-cli or supply an exported KiCad XML netlist.") from exc
        except subprocess.SubprocessError as exc:
            raise ValueError("KiCad could not export this schematic. Check it in the schematic editor.") from exc
        return (Path(tmp) / "circuit.xml").read_bytes()


def inspect_kicad_xml(data):
    """Count declared native contacts without inferring supported DSP models."""
    text = data.decode("utf-8-sig")
    if re.search(r"<!\s*(?:DOCTYPE|ENTITY)\b", text, re.IGNORECASE):
        raise ValueError("KiCad XML must not contain DTD or entity declarations.")
    try:
        root = ElementTree.fromstring(text)
    except ElementTree.ParseError as exc:
        raise ValueError("Invalid KiCad XML netlist.") from exc
    if (root.tag != "export" or len(root.findall("design")) != 1
            or len(root.findall("design/sheet")) != 1
            or len(root.findall("components")) != 1 or len(root.findall("nets")) != 1):
        raise ValueError("Expected a single-sheet KiCad XML netlist.")

    refs, names, pins = set(), set(), set()
    for part in root.findall("components/comp"):
        ref = part.get("ref", "")
        if not ref or ref != ref.strip() or ref in refs:
            raise ValueError("Missing or duplicate KiCad component reference.")
        refs.add(ref)
    for net in root.findall("nets/net"):
        name = net.get("name", "")
        contacts = net.findall("node")
        if not name or name != name.strip() or name in names or not contacts:
            raise ValueError("Missing, duplicate or empty KiCad net.")
        names.add(name)
        for contact in contacts:
            ref, number = contact.get("ref"), contact.get("pin", "")
            key = (ref, number)
            if ref not in refs or not number or number != number.strip() or key in pins:
                raise ValueError("Unknown, missing or duplicate KiCad pin contact.")
            pins.add(key)
    if not refs or not pins:
        raise ValueError("The KiCad XML does not declare any component contacts.")
    return {"components": len(refs), "nets": len(names), "pin_contacts": len(pins)}


def read_kicad(data, *, custom_diodes=None):
    try:
        root = ElementTree.fromstring(data)
    except ElementTree.ParseError as exc:
        raise ValueError("Invalid KiCad XML netlist.") from exc
    if root.tag != "export" or len(root.findall("design/sheet")) != 1:
        raise ValueError("Expected a single-sheet KiCad XML netlist.")

    if len(root.findall("components")) != 1 or len(root.findall("nets")) != 1:
        raise ValueError("Expected one KiCad component list and one net list.")
    lib_pins = {}
    for symbol in root.findall("libparts/libpart"):
        lib, kind = symbol.get("lib"), symbol.get("part")
        for pin in symbol.findall("pins/pin"):
            key = (lib, kind, pin.get("num"))
            # Ambiguous library declarations cannot corroborate an alias.
            lib_pins[key] = None if key in lib_pins else (pin.get("type"), pin.get("name", ""))
    parts, symbols = {}, {}
    for part in root.findall("components/comp"):
        ref = part.get("ref", "")
        symbol = part.find("libsource")
        kind = symbol.get("part") if symbol is not None else None
        literal = (part.findtext("value") or "").strip()
        if ref in parts or not re.fullmatch(r"[RCLOD][0-9]+", ref):
            raise ValueError(f"Unsupported or duplicate KiCad reference: {ref}.")
        if part.find("property[@name='dnp']") is not None:
            raise ValueError(f"Resolve the unpopulated component {ref} before conversion.")
        if ref.startswith("O"):
            if kind != "IdealOpAmp" or literal != "IdealOpAmp":
                raise ValueError(f"{ref} requires an explicit IdealOpAmp symbol.")
            literal = None
        elif ref.startswith("D"):
            allowed = DIODE_MODELS.get((kind or "").removesuffix("_Small"), ())
            if custom_diodes and ref in custom_diodes:
                if kind not in ("D", "D_Small") or literal.lower() != custom_diodes[ref]:
                    raise ValueError(f"{ref} requires the explicit generic diode symbol and declared model.")
            elif literal.lower() not in allowed:
                raise ValueError(f"{ref} requires an explicit diode model compatible with its KiCad symbol.")
        elif kind not in (ref[0], ref[0] + "_Small") or len(literal.split()) != 1:
            raise ValueError(f"Unsupported KiCad symbol or missing value for {ref}.")
        parts[ref] = literal
        if symbol is not None:
            symbols[ref] = (symbol.get("lib"), kind)

    def matches_role(contact, expected):
        pin_type, name = expected
        function = contact.get("pinfunction", "")
        if contact.get("pintype") != pin_type:
            return False
        if function == name:
            return True
        # KiCad 10.0.8 decorates named net contacts (e.g. K_1, -_2) but
        # retains the canonical names in libparts. Require both to agree.
        number = contact.get("pin")
        key = (*symbols[contact.get("ref")], number)
        return bool(name) and function == f"{name}_{number}" and lib_pins.get(key) == expected

    # Preserve named ports, giving each other net a unique SPICE-safe identifier.
    nets, pins, used = {}, {}, set()
    ports = {"in": "in", "out": "out", "gnd": "0", "0": "0"}
    for net in root.findall("nets/net"):
        name = net.get("name", "")
        node = ports.get(name.removeprefix("/").lower(), f"n{len(nets)}")
        if not name or name in nets or node in used or name.startswith("unconnected-"):
            raise ValueError(f"Ambiguous or unconnected KiCad net: {name}.")
        contacts = net.findall("node")
        if not contacts or (node not in ports.values() and len(contacts) < 2):
            raise ValueError(f"Open KiCad net: {name}.")
        nets[name] = node
        used.add(node)
        for contact in contacts:
            ref, number = contact.get("ref"), contact.get("pin")
            key = (ref, number)
            if ref not in parts or key in pins:
                raise ValueError(f"Unknown or duplicate KiCad pin: {ref}.{number}.")
            if ref.startswith("O"):
                role = {"1": ("output", ""), "2": ("input", "-"), "3": ("input", "+")}
                if number not in role or not matches_role(contact, role[number]):
                    raise ValueError(f"Unrecognized ideal amplifier pin: {ref}.{number}.")
            elif number not in ("1", "2") or contact.get("pintype") != "passive":
                raise ValueError(f"Expected two passive pins on {ref}.")
            elif ref.startswith("D") and not matches_role(contact, ("passive", {"1": "K", "2": "A"}[number])):
                raise ValueError(f"{ref} requires KiCad pin 1 (K) and pin 2 (A).")
            pins[key] = name
    if not {"in", "out", "0"} <= used:
        raise ValueError("Label the KiCad ports IN, OUT and GND.")

    lines, origins = [], []
    for ref, literal in parts.items():
        numbers = ("1", "2", "3") if literal is None else ("1", "2")
        if any((ref, n) not in pins for n in numbers):
            raise ValueError(f"Missing KiCad pin on {ref}.")
        labels = {n: pins[ref, n] for n in numbers}
        # Keep original pin numbers in the evidence. SPICE puts the anode first.
        order = ("2", "1") if ref.startswith("D") else numbers
        fields = [ref, *(nets[labels[n]] for n in order)]
        if literal is not None:
            fields.append(literal)
        lines.append(" ".join(fields))
        origins.append({"kind": "kicad", "page": 1, "reference": ref, "pin_nets": labels})
    graph = parse_netlist("\n".join(lines))
    for part, origin in zip(graph["components"], origins, strict=True):
        part["origin"] = origin
    return graph
