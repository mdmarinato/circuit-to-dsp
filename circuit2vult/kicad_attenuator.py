"""Topology-only pilot for a two-jack passive attenuator in KiCad."""

from hashlib import sha256
import math
import re

from .kicad import available_port, component_value, parse_kicad_xml
from circuit2dsp.circuit_graph import parse_netlist

JACK = ("-lmp-synth", "Jack_WQP-PJ398")
RESISTOR = ("-lmp", "R_1%_0W166")
SYMBOL_PINS = {JACK: {"S", "T", "TN"}, RESISTOR: {"1", "2"}}


def _symbol(element):
    return element.get("lib"), element.get("part")


def _pins(entries, expected, *, library=False):
    numbers = [entry.get("num") for entry in entries]
    if len(numbers) != len(expected) or set(numbers) != expected:
        raise ValueError("Unexpected or duplicate attenuator symbol pin.")
    if library and any(entry.get("type") != "passive" or entry.get("name", "") for entry in entries):
        raise ValueError("Attenuator library pins must be unnamed passive contacts.")


def inspect_attenuator(data):
    """Return exact pin evidence, not a netlist, audio model or port assignment."""
    root = parse_kicad_xml(data)
    parts = root.findall("components/comp")
    candidates = [part for part in parts
                  if any(_symbol(src) == JACK for src in part.findall("libsource"))]
    if not candidates:
        return None
    if (root.tag != "export" or len(root.findall("design")) != 1
            or len(root.findall("design/sheet")) != 1
            or len(root.findall("components")) != 1 or len(root.findall("nets")) != 1
            or len(root.findall("libparts")) != 1 or len(candidates) != 2 or len(parts) != 5):
        raise ValueError("The pilot requires a single sheet with two supported jacks and three resistors.")

    for spec, expected in SYMBOL_PINS.items():
        declarations = [entry for entry in root.findall("libparts/libpart")
                        if _symbol(entry) == spec]
        if len(declarations) != 1 or len(declarations[0].findall("pins")) != 1:
            raise ValueError("Missing or duplicate attenuator library declaration.")
        _pins(declarations[0].findall("pins/pin"), expected, library=True)

    jacks, resistor_values, expected_contacts = set(), {}, {}
    for part in parts:
        ref = part.get("ref", "")
        sources = part.findall("libsource")
        if len(sources) != 1 or not re.fullmatch(r"(?:J|R)[1-9][0-9]{0,3}", ref) or ref in expected_contacts:
            raise ValueError("Missing or duplicate attenuator component identity.")
        symbol = _symbol(sources[0])
        if symbol != (JACK if ref.startswith("J") else RESISTOR):
            raise ValueError(f"Unsupported symbol for attenuator component {ref}.")
        if len(part.findall("units")) != 1 or len(part.findall("units/unit")) != 1:
            raise ValueError(f"{ref} must declare one KiCad unit.")
        unit = part.find("units/unit")
        if unit.get("name") != "A" or len(unit.findall("pins")) != 1:
            raise ValueError(f"{ref} must declare the verified unit A pin set.")
        _pins(unit.findall("pins/pin"), SYMBOL_PINS[symbol])
        for prop in part.findall("property") + part.findall("fields/field"):
            key = prop.get("name", "").strip().lower()
            if key in {"dnp", "exclude_from_sim"} or key.startswith(("sim.", "spice_", "spice.")):
                raise ValueError(f"{ref} has an unsupported assembly or simulation override.")
        expected_contacts[ref] = SYMBOL_PINS[symbol]
        literal = (part.findtext("value") or "").strip()
        if len(part.findall("value")) != 1:
            raise ValueError(f"{ref} must have exactly one value.")
        if symbol == JACK:
            if literal != "WQP-PJ398":
                raise ValueError(f"{ref} needs the declared WQP-PJ398 jack.")
            jacks.add(ref)
        else:
            value = component_value(literal, ref, "R")
            ohms = parse_netlist(f"{ref} in out {value}")["components"][0]["value"]
            if not math.isfinite(ohms) or not 1 <= ohms <= 10_000_000:
                raise ValueError(f"{ref} must be between 1 Ω and 10 MΩ.")
            resistor_values[ref] = {"literal": literal, "ohms": ohms}

    by_net, contacts = {}, {}
    for net in root.findall("nets/net"):
        name = net.get("name", "")
        if not name or name != name.strip() or len(name) > 128 or not name.isprintable() or name in by_net:
            raise ValueError("Invalid or duplicate attenuator net name.")
        by_net[name] = set()
        for node in net.findall("node"):
            ref, pin = node.get("ref"), node.get("pin")
            key = (ref, pin)
            if pin not in expected_contacts.get(ref, ()) or key in contacts:
                raise ValueError("Unknown or duplicate attenuator contact.")
            expected_type = "passive+no_connect" if pin == "TN" else "passive"
            if node.get("pintype") != expected_type or node.get("pinfunction"):
                raise ValueError(f"Unexpected contact type for {ref}.{pin}.")
            by_net[name].add(key)
            contacts[key] = (name, expected_type)
    expected_keys = {(ref, pin) for ref, pins in expected_contacts.items() for pin in pins}
    if len(by_net) != 6 or set(contacts) != expected_keys:
        raise ValueError("Expected six nets with all twelve original attenuator contacts.")

    jack_order = sorted(jacks)
    no_connect = []
    for ref in jack_order:
        name, _ = contacts[ref, "TN"]
        if by_net[name] != {(ref, "TN")} or name.removeprefix("/") != f"unconnected-({ref}-PadTN)":
            raise ValueError(f"{ref}.TN must be its own explicit no-connect.")
        no_connect.append(name)

    ret_a, ret_b = (contacts[ref, "S"][0] for ref in jack_order)
    tips = [contacts[ref, "T"][0] for ref in jack_order]
    boundary = {ret_a, *tips, *no_connect}
    if (ret_a != ret_b or len(boundary) != 5
            or not all(available_port(name) and not name.lower().lstrip("/").startswith("unconnected-")
                       for name in [ret_a, *tips])):
        raise ValueError("Both sleeves must share a return, with distinct and safe tip nets.")
    [center] = set(by_net) - boundary

    def leg(net, jack_pins):
        endpoints = by_net[net] - jack_pins
        if len(endpoints) != 1 or not jack_pins <= by_net[net]:
            raise ValueError("Each attenuator boundary must attach to exactly one resistor.")
        [(ref, pin)] = endpoints
        if ref not in resistor_values or contacts[ref, "2" if pin == "1" else "1"][0] != center:
            raise ValueError("All three attenuator legs must meet on one internal node.")
        return ref

    shunt = leg(ret_a, {(ref, "S") for ref in jack_order})
    series = [leg(tip, {(ref, "T")}) for ref, tip in zip(jack_order, tips, strict=True)]
    if len({shunt, *series}) != 3 or len(by_net[center]) != 3:
        raise ValueError("Expected three distinct fixed resistor legs.")

    return {
        "schema_version": 1,
        "status": "topology_only",
        "source_sha256": sha256(data).hexdigest(),
        "scope": "two-jack passive attenuator; both TS plugs inserted",
        "return_net": ret_a,
        "center_net": center,
        "tip_options": [{"jack": ref, "net": tip, "series_resistor": resistor}
                        for ref, tip, resistor in zip(jack_order, tips, series, strict=True)],
        "shunt_resistor": shunt,
        "resistors": resistor_values,
        "contacts": [{"ref": ref, "pin": pin, "net": name, "type": kind}
                     for (ref, pin), (name, kind) in sorted(contacts.items())],
        "model_requirements": ["input jack choice", "explicit output load"],
    }


def project_attenuator(evidence, input_jack, load_ohms):
    """Build the explicit ideal-source / resistive-load model of verified pins."""
    options = {option["jack"]: option for option in evidence["tip_options"]}
    if not isinstance(input_jack, str) or input_jack not in options:
        raise ValueError("Choose an exact input jack from the verified schematic.")
    if type(load_ohms) is not int or not 1000 <= load_ohms <= 100_000_000:
        raise ValueError("Enter a whole-number output load from 1000 to 100000000 ohms.")
    inlet = options[input_jack]
    [outlet] = [option for jack, option in options.items() if jack != input_jack]
    branches = (inlet["series_resistor"], outlet["series_resistor"], evidence["shunt_resistor"])
    values = evidence["resistors"]
    # Preserve the XML pin order in the normalized graph even when the
    # resistor solver itself is insensitive to orientation.
    names = {inlet["net"]: "in", outlet["net"]: "out",
             evidence["center_net"]: "pad", evidence["return_net"]: "0"}
    original = {ref: {} for ref in branches}
    for contact in evidence["contacts"]:
        if contact["ref"] in original:
            original[contact["ref"]][contact["pin"]] = contact["net"]
    lines = []
    for ref in branches:
        p1, p2 = (names[original[ref][pin]] for pin in ("1", "2"))
        lines.append(f"{ref} {p1} {p2} {values[ref]['ohms']:.15g}")
    lines.append(f"Rload out 0 {load_ohms}")
    graph = parse_netlist("\n".join(lines))
    for part, ref in zip(graph["components"][:-1], branches, strict=True):
        part["origin"] = {"kind": "kicad", "reference": ref, "pin_nets": original[ref],
                          "value_label": values[ref]["literal"]}
    graph["components"][-1]["origin"] = {"kind": "application_assumption",
                                          "role": "output_load", "load_ohms": load_ohms}
    rs_in, rs_out, rp = (values[ref]["ohms"] for ref in branches)
    center = rp * (rs_out + load_ohms) / (rp + rs_out + load_ohms)
    gain = center / (rs_in + center) * load_ohms / (rs_out + load_ohms)
    model = {"source_sha256": evidence["source_sha256"], "input_jack": input_jack,
             "output_jack": outlet["jack"], "input_net": inlet["net"],
             "output_net": outlet["net"], "return_net": evidence["return_net"],
             "load_ohms": load_ohms, "assumptions": ["ideal voltage source", "resistive output load",
                                                    "both TS plugs inserted"],
             "gain": gain, "gain_db": 20 * math.log10(gain)}
    return graph, model
