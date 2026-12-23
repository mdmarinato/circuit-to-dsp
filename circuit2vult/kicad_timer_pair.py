"""Translate only an expressly annotated, pin-verified ideal timer pair."""

from hashlib import sha256
import re
from xml.etree import ElementTree

from .kicad import inspect_kicad_xml
from .timer_pair import ASTABLE, ONESHOT
from .timer_pair_audio import timer_pair_artifacts

FIELD = "C2DSP_TIMER"
MODELS = {"ASTABLE": ("IdealAstable", ASTABLE),
          "ONESHOT": ("IdealOneShot", ONESHOT)}
SUPPLY = ("Circuit2DSP", "DCSource")
TIMER_PINS = {
    "ASTABLE": ("VDD", "TIMING", "DISCHARGE", "CLOCK", "RESET", "GND"),
    "ONESHOT": ("VDD", "TIMING", "TRIGGER", "OUT", "RESET", "GND"),
}
TIMER_TYPES = {
    "ASTABLE": ("power_in", "input", "passive", "output", "input", "power_in"),
    "ONESHOT": ("power_in", "input", "input", "output", "input", "power_in"),
}


def annotations(part, field):
    fields = [(x.text or "").strip() for x in part.findall("fields/field")
              if x.get("name") == field]
    props = [(x.get("value") or "").strip() for x in part.findall("property")
             if x.get("name") == field]
    return fields, props


def units_match(part, expected):
    # KiCad 10 lists the exact installed unit pins, separately from the
    # library declarations and the contacts of each net. Require all three.
    units = part.findall("units/unit")
    pins = [n.get("num") for n in part.findall("units/unit/pins/pin")]
    return (len(part.findall("units")) == 1 and len(units) == 1
            and units[0].get("name") == "A" and len(pins) == len(expected)
            and set(pins) == set(expected))


def timer_pair_kicad_artifacts(data, *, topology=None):
    """Return None for normal XML; fail closed on malformed annotated circuits."""
    if topology is None:
        topology = inspect_kicad_xml(data)
    root = ElementTree.fromstring(data.decode("utf-8-sig"))
    parts = root.findall("components/comp")
    if not any(any(annotations(part, FIELD)) for part in parts):
        return None

    symbols, definitions = {}, {}
    for symbol in root.findall("libparts/libpart"):
        key = symbol.get("lib"), symbol.get("part")
        if key in definitions:
            raise ValueError("Duplicate KiCad library symbol definition.")
        pins = symbol.findall("pins/pin")
        pin_numbers = [p.get("num") for p in pins]
        if len(set(pin_numbers)) != len(pin_numbers):
            raise ValueError("Duplicate KiCad symbol pin.")
        definitions[key] = {p.get("num"): (p.get("name", ""), p.get("type")) for p in pins}

    for part in parts:
        ref = part.get("ref", "")
        if not re.fullmatch(r"[URCV][0-9]+", ref):
            raise ValueError(f"Unsupported KiCad timer-pair reference {ref}.")
        propnames = {x.get("name", "") for x in part.findall("property") + part.findall("fields/field")}
        if "dnp" in propnames or any(name.lower().startswith(("sim.", "spice_")) for name in propnames):
            raise ValueError(f"Unpopulated or alternate simulation model on {ref}.")
        if any(name.startswith("C2DSP_") and name != FIELD for name in propnames):
            raise ValueError(f"Mixed profile fields on {ref}.")
        libsource = part.findall("libsource")
        if len(libsource) != 1:
            raise ValueError(f"Missing or duplicate KiCad library source for {ref}.")
        key = libsource[0].get("lib"), libsource[0].get("part")
        fields, props = annotations(part, FIELD)
        values = part.findall("value")
        if len(values) != 1:
            raise ValueError(f"Missing or duplicate value for {ref}.")
        literal = (values[0].text or "").strip()
        model = None
        if ref.startswith("U"):
            if len(fields) != 1 or len(props) > 1 or (props and props != fields) or fields[0] not in MODELS:
                raise ValueError(f"Set one unambiguous {FIELD} field on {ref}.")
            role = fields[0]
            symbol, model = MODELS[role]
            if key != ("Circuit2DSP", symbol) or literal != symbol:
                raise ValueError(f"{ref} needs the explicit {symbol} primitive, not a physical timer.")
            names, types = TIMER_PINS[role], TIMER_TYPES[role]
            expected = {str(i): (n, t) for i, (n, t) in enumerate(zip(names, types, strict=True), 1)}
            if definitions.get(key) != expected:
                raise ValueError(f"Incorrect library pin roles on {ref}.")
        else:
            if fields or props or len(literal.split()) != 1:
                raise ValueError(f"Expected only one literal value on {ref}.")
            expected = definitions.get(key, {})
            if ref.startswith("V"):
                if key != SUPPLY or list(sorted(expected)) != ["1", "2"]:
                    raise ValueError(f"{ref} needs the explicit DC supply primitive.")
                if expected not in ({"1": ("+", "passive"), "2": ("-", "passive")},
                                    {"1": ("+", "power_out"), "2": ("-", "power_out")}):
                    raise ValueError(f"Wrong supply pin polarity or type on {ref}.")
            elif (key not in {("Device", ref[0]), ("Device", ref[0] + "_Small")}
                  or set(expected) != {"1", "2"} or any(t != "passive" for _, t in expected.values())):
                raise ValueError(f"{ref} needs a two-pin passive R or C symbol.")
        if not units_match(part, expected):
            raise ValueError(f"{ref} needs one declared unit with exactly the supported pins.")
        symbols[ref] = (literal, model, expected)

    nets, contacts, used = {}, {}, set()
    for net in sorted(root.findall("nets/net"), key=lambda n: n.get("name")):
        name = net.get("name")
        plain = name.removeprefix("/").lower()
        node = {"ground": "0", "gnd": "0", "0": "0", "out": "out"}.get(plain, f"n{len(nets)}")
        pins = net.findall("node")
        if (node in used or plain.startswith("unconnected-")
                or (len(pins) < 2 and node != "out")):
            raise ValueError(f"Ambiguous, open or unconnected timer-pair net: {name}.")
        used.add(node)
        nets[name] = node
        for contact in pins:
            ref, number = contact.get("ref"), contact.get("pin")
            role = symbols[ref][2].get(number)
            if role is None:
                raise ValueError(f"Unexpected hidden or extra pin {ref}.{number}.")
            pin_name, pin_type = role
            function = contact.get("pinfunction", "")
            accepted = {pin_name, f"{pin_name}_{number}"} if pin_name else {""}
            if function not in accepted or contact.get("pintype") != pin_type:
                raise ValueError(f"Native contact does not corroborate pin role {ref}.{number}.")
            contacts[ref, number] = name

    rows = ["Native KiCad ideal two-timer oscillator"]
    pin_nets = {}
    for ref, (literal, model, expected) in sorted(symbols.items()):
        if any((ref, num) not in contacts for num in expected):
            raise ValueError(f"Missing connected timer-pair pin on {ref}.")
        source_nets = {num: contacts[ref, num] for num in sorted(expected)}
        pin_nets[ref] = source_nets
        ordered = [nets[name] for name in source_nets.values()]
        if model == ONESHOT and ordered[3] != "out":
            raise ValueError("Label the one-shot output OUT.")
        rows.append(" ".join([f"X{ref}" if model else ref, *ordered, model or literal]))
    if "0" not in used:
        raise ValueError("Label the common return GND.")
    netlist = "\n".join([*rows, ".end", ""]).encode("ascii")
    result = timer_pair_artifacts(netlist)
    result["source_sha256"] = sha256(data).hexdigest()
    result["translated_netlist_sha256"] = sha256(netlist).hexdigest()
    result["translated_netlist"] = netlist.decode("ascii")
    result["source_format"] = "kicad_xml"
    result["native_topology"] = {**topology, "source_sha256": result["source_sha256"]}
    result["native_pin_nets"] = pin_nets
    return result


def main():
    """Local .kicad_sch or XML conversion; the HTTP endpoint never runs KiCad."""
    import argparse
    import base64
    import json
    from pathlib import Path

    from .kicad import export_xml

    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("input", type=Path)
    cli.add_argument("out", type=Path, help="new output directory")
    args = cli.parse_args()
    try:
        source_type = args.input.suffix.lower()
        if source_type not in (".kicad_sch", ".xml"):
            raise ValueError("Use a .kicad_sch or exported XML file.")
        if args.out.exists() or args.out.is_symlink():
            raise ValueError("Use a new output directory.")
        limit = 10 * 1024 * 1024
        with args.input.open("rb") as source:
            data = source.read(limit + 1)
        if not 0 < len(data) <= limit:
            raise ValueError("Use a KiCad input of up to 10 MB.")
        xml = export_xml(data) if source_type == ".kicad_sch" else data
        if not 0 < len(xml) <= limit:
            raise ValueError("Use a KiCad XML export of up to 10 MB.")
        result = timer_pair_kicad_artifacts(xml)
        if result is None:
            raise ValueError(f"Annotate the ideal timer symbols with {FIELD}.")
        if source_type == ".kicad_sch":
            result["original_schematic_sha256"] = sha256(data).hexdigest()
        files = {
            "exported-netlist.xml": xml,
            "two-timer-recognized.cir": result.pop("translated_netlist").encode("ascii"),
            "two-timer-preview.wav": base64.b64decode(result.pop("wav"), validate=True),
            "two-timer-audio.c": result.pop("c_source").encode("ascii"),
            "two-timer-conversion.json": (json.dumps(result, indent=2) + "\n").encode("utf-8"),
        }
        args.out.mkdir()
        for name, content in files.items():
            with (args.out / name).open("xb") as file:
                file.write(content)
    except (ValueError, OSError) as exc:
        cli.error(str(exc))


if __name__ == "__main__":
    main()
