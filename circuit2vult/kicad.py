"""Read single-sheet KiCad connectivity without inferring pins from drawing geometry."""

from pathlib import Path
from hashlib import sha256
import math
import re
import subprocess
from tempfile import TemporaryDirectory

from defusedxml import ElementTree

from circuit2dsp.circuit_graph import SCALE, parse_netlist
from circuit2dsp.diodes import MODELS


# A generic diode needs a named junction model. More specific symbols must agree with it.
POT_SYMBOL = ("Device", "R_Potentiometer")
POT_PINS = ("1", "2", "3")
POT_SIM_FIELDS = {"Sim.Device": "R", "Sim.Type": "POT", "Sim.Pins": "1=r0 2=wiper 3=r1"}
CANONICAL_PORTS = {"in":"in", "out":"out", "gnd":"return", "0":"return"}
ROLE_NODES = {"in":"in", "out":"out", "return":"0"}
MAX_PORT_CHOICES = 64
# KiCad labels are EDA engineering notation, not raw SPICE tokens. In
# particular, upper-case M is mega here, while bare M in SPICE is milli.
PASSIVE_UNITS = {"R": r"(?:[Ωω]|(?i:ohms?))", "C": "F", "L": "H"}
EDA_SPACE = r"[ \t\u00a0\u202f]*"
EDA_SCALE = r"(?i:meg)|[kKgGmMuUµμnNpP]"
EDA_DECIMAL = r"(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)"


def kicad_passive_literal(value, kind):
    """Translate an unambiguous KiCad passive label at the dialect boundary."""
    unit = PASSIVE_UNITS[kind]
    standard = re.fullmatch(
        rf"({EDA_DECIMAL})(?:{EDA_SPACE}({EDA_SCALE}))?(?:{EDA_SPACE}{unit})?", value)
    embedded_scale = EDA_SCALE + ("|[Rr]" if kind == "R" else "")
    embedded = re.fullmatch(
        rf"([0-9]+)({embedded_scale})([0-9]+)(?:{EDA_SPACE}{unit})?", value)
    if standard:
        number, scale = standard.groups()
        # KiCad can pass bare 1F into a SPICE deck, where F is femto.
        # Require an unambiguous unitless farad value or explicit prefix.
        if kind == "C" and scale is None and value.endswith("F"):
            raise ValueError("Use a unitless number for farads or a prefixed value such as 100nF.")
    elif embedded:
        left, scale, right = embedded.groups()
        number = f"{left}.{right}"
    else:
        raise ValueError("Use one finite and positive literal passive value with the matching KiCad unit.")
    if scale == "M":
        return number + "meg"
    if scale in (None,"r","R"):
        return number
    return number + scale.lower().replace("µ","u").replace("μ","u")


class KiCadConversionBlocked(ValueError):
    """A verified XML field blocked conversion, not a proposed circuit edit."""

    def __init__(self, code, detail, next_step, **evidence):
        super().__init__(detail)
        self.diagnostic = {"code": code, "detail": detail, "next_step": next_step, **evidence}


def component_value(literal, ref, kind):
    try:
        value = kicad_passive_literal(literal, kind)
        parsed = re.fullmatch(rf"({EDA_DECIMAL})(meg|[gkmunp]?)",value)
        magnitude = float(parsed[1]) * SCALE[parsed[2]]
        if not math.isfinite(magnitude) or magnitude <= 0:
            raise ValueError("Component values must be finite and positive.")
        return value
    except ValueError as exc:
        raise KiCadConversionBlocked(
            "invalid_value" if literal else "missing_value", f"{ref}: {exc}",
            f"Check the {ref} value against the source schematic or BOM; enter a verified literal value in KiCad and export XML again.",
            reference=ref, expected_component=kind,
        ) from exc


class KiCadPortsRequired(ValueError):
    def __init__(self, choices, suggested):
        super().__init__("Label the KiCad ports IN, OUT and GND, or choose their nets in Studio.")
        self.choices = choices
        self.suggested = suggested


def available_port(name):
    base = name.rsplit("/", 1)[-1]
    return (bool(base) and len(name.encode("utf-8")) <= 128 and name.isprintable()
            and not re.fullmatch(
                r"(?i:[+−-].+|V[+−-]|V(?:CC|DD|EE|SS|BAT|BUS|REF)(?:[0-9_].*)?|"
                r"(?:AV|DV)(?:CC|DD|EE|SS)(?:[0-9_].*)?|\d+(?:\.\d+)?V(?:[0-9_].*)?)",base))


def choose_port_nets(counts, bindings):
    grouped = {role: [] for role in ROLE_NODES}
    for name in counts:
        role = CANONICAL_PORTS.get(name.removeprefix("/").lower())
        if role is not None:
            grouped[role].append(name)
    suggested = {role: names[0] for role, names in grouped.items() if len(names) == 1}
    if bindings is None and len(suggested) == 3:
        return suggested
    options = [name for name in counts if available_port(name)]
    if bindings is None:
        if len(options) > MAX_PORT_CHOICES or len(options) < 3:
            raise ValueError("Label the KiCad ports IN, OUT and GND.")
        singletons = {name for name,n in counts.items() if n == 1}
        if len(singletons) > 3 or not singletons.issubset(options):
            raise ValueError("Open KiCad nets remain outside a supported three-port circuit.")
        raise KiCadPortsRequired(options,suggested)
    if (set(bindings) != set(ROLE_NODES) or not all(isinstance(n,str) for n in bindings.values())
            or len(set(bindings.values())) != 3):
        raise ValueError("Choose three distinct KiCad nets for input, output and return.")
    if any(name not in options for name in bindings.values()):
        raise ValueError("Choose existing signal nets, not power rails, for the KiCad ports.")
    return bindings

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


LEGACY_SCHEMATIC_MESSAGE = (
    "This is a legacy KiCad schematic (.sch), not a netlist. Open it with a compatible "
    "KiCad version and matching symbol libraries, verify the connections, then export non-empty KiCad XML. "
    "If the source cannot be opened reliably, request a current XML netlist from its author."
)


def is_legacy_kicad_schematic(data):
    head = data[:96].removeprefix(b"\xef\xbb\xbf").split(b"\n", 1)[0].removesuffix(b"\r")
    return re.fullmatch(rb"EESchema Schematic File Version [0-9]{1,3}", head) is not None


def parse_kicad_xml(data):
    text = data.decode("utf-8-sig")
    if re.search(r"<!\s*(?:DOCTYPE|ENTITY)\b", text, re.IGNORECASE):
        raise ValueError("KiCad XML must not contain DTD or entity declarations.")
    try:
        root = ElementTree.fromstring(text, forbid_dtd=True)
    except ElementTree.ParseError as exc:
        raise ValueError("Invalid KiCad XML netlist.") from exc
    return root


class KiCadHierarchyRequired(ValueError):
    """A populated hierarchy must not reach single-sheet model projection."""


def validate_net_codes(nets):
    """Reject contradictory explicit net identities; permit older uncoded XML."""
    codes = [net.get("code") for net in nets]
    if not any(code is not None for code in codes):
        return
    if (any(code is None or not re.fullmatch(r"[1-9][0-9]{0,9}", code) for code in codes)
            or len(set(codes)) != len(codes)):
        raise ValueError("Missing, invalid or duplicate KiCad net code. Re-export the complete netlist.")


def inspect_kicad_xml(data):
    """Count declared native contacts without inferring supported DSP models."""
    root = parse_kicad_xml(data)
    sheets = root.findall("design/sheet")
    if (root.tag != "export" or len(root.findall("design")) != 1
            or not sheets
            or len(root.findall("components")) != 1 or len(root.findall("nets")) != 1):
        raise ValueError("Expected a single-sheet KiCad XML netlist.")

    if not root.findall("components/comp") and not root.findall("nets/net"):
        if len(sheets) > 1:
            raise ValueError(
                f"This KiCad XML lists {len(sheets)} sheets but contains no components or nets. "
                "Re-export the original project with matching symbol libraries and verify the populated nets. "
                "Multi-sheet conversion is not supported; use a verified single-sheet export for this circuit."
            )
        raise ValueError(
            "The KiCad XML export is empty: no components or nets. Open the original schematic "
            "in a compatible KiCad version with matching libraries, verify the connections, then export XML again. "
            "If the source cannot be opened reliably, request a current XML netlist from its author."
        )
    if len(sheets) != 1:
        raise KiCadHierarchyRequired("Expected a single-sheet KiCad XML netlist.")
    validate_net_codes(root.findall("nets/net"))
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


def placeholder_value_evidence(data, cause):
    """List exact stock passive placeholders on an already-blocked XML path."""
    issue = cause.diagnostic
    if issue["code"] != "invalid_value":
        return None
    root = parse_kicad_xml(data)
    placeholders = []
    for part in root.findall("components/comp"):
        ref = part.get("ref", "")
        if not re.fullmatch(r"[RCL][0-9]{1,8}", ref):
            continue
        kind = ref[0]
        links, values = part.findall("libsource"), part.findall("value")
        fields = part.findall("fields/field") + part.findall("property")
        flags = {field.get("name", "").lower() for field in fields}
        if (len(links) == len(values) == 1 and links[0].get("lib") == "Device"
                and links[0].get("part") in (kind, kind + "_Small")
                and not list(values[0]) and (values[0].text or "").strip() == kind
                and not flags & {"dnp", "exclude_from_sim"}
                and not any(flag.startswith(("sim.", "spice_")) for flag in flags)):
            placeholders.append({"reference": ref, "literal": kind})
    if not any(part["reference"] == issue["reference"] for part in placeholders):
        return None
    placeholders.sort(key=lambda x: (x["literal"], int(x["reference"][1:]), x["reference"]))
    return {"placeholder_value_count": len(placeholders), "placeholder_values": placeholders[:8]}


def missing_lm324_power_contacts(root):
    """Report absent rows in the exported XML, not a physical supply diagnosis."""
    stock = ("Amplifier_Operational", "LM324")
    libraries = [part for part in root.findall("libparts/libpart")
                 if (part.get("lib"), part.get("part")) == stock]
    if len(libraries) != 1 or len(libraries[0].findall("pins")) != 1:
        return []
    pin_defs = libraries[0].findall("pins/pin")
    supply = {"4": "V+", "11": "V-"}
    if (len({pin.get("num") for pin in pin_defs}) != len(pin_defs)
            or {pin.get("num"): pin.get("name") for pin in pin_defs
                if pin.get("type") == "power_in"} != supply):
        return []
    signal = {pin.get("num") for pin in pin_defs if pin.get("type") in {"input", "output"}}
    per_ref = {}
    for node in root.findall("nets/net/node"):
        per_ref.setdefault(node.get("ref"), set()).add(node.get("pin"))
    evidence = []
    for part in root.findall("components/comp"):
        ref, links = part.get("ref", ""), part.findall("libsource")
        if (len(links) != 1 or not re.fullmatch(r"U[1-9][0-9]{0,5}", ref)
                or (links[0].get("lib"), links[0].get("part")) != stock):
            continue
        flags = {prop.get("name", "").lower() for prop in
                 part.findall("fields/field") + part.findall("property")}
        contacts = per_ref.get(ref, set())
        missing = [pin for pin in supply if pin not in contacts]
        if missing and contacts & signal and not (
                flags & {"dnp", "exclude_from_sim"}
                or any(flag.startswith(("sim.", "spice_")) for flag in flags)):
            evidence.append({"reference": ref, "pins": missing})
            if len(evidence) == 8:
                break
    return evidence


def physical_timer_pair_diagnostic(data, cause):
    """Explain an unsupported physical LM555 pair without projecting a model."""
    if not isinstance(cause, KiCadConversionBlocked) or cause.diagnostic["code"] != "unsupported_model":
        return None
    root = parse_kicad_xml(data)
    stock = "Timer", "LM555xN"
    libraries = [part for part in root.findall("libparts/libpart")
                 if (part.get("lib"), part.get("part")) == stock]
    if len(libraries) != 1:
        return None
    definitions = libraries[0].findall("pins/pin")
    expected = {"1": ("GND", "power_in"), "2": ("TR", "input"), "3": ("Q", "output"),
                "4": ("R", "input"), "5": ("CV", "input"), "6": ("THR", "input"),
                "7": ("DIS", "input"), "8": ("VCC", "power_in")}
    if len(definitions) != len(expected) or {
        pin.get("num"): (pin.get("name"), pin.get("type")) for pin in definitions
    } != expected:
        return None

    devices = set()
    for part in root.findall("components/comp"):
        links = part.findall("libsource")
        if not any((link.get("lib"), link.get("part")) == stock for link in links):
            continue
        ref = part.get("ref", "")
        flags = {prop.get("name", "").lower() for prop in
                 part.findall("fields/field") + part.findall("property")}
        if (len(links) != 1 or not re.fullmatch(r"U[1-9][0-9]{0,5}", ref)
                or flags & {"dnp", "exclude_from_sim", "c2dsp_timer"}
                or any(flag.startswith(("sim.", "spice_")) for flag in flags)):
            return None
        devices.add(ref)
    if len(devices) != 2:
        return None

    def matches(contact, number):
        name, typ = expected[number]
        return (contact.get("ref") in devices and contact.get("pin") == number
                and contact.get("pinfunction") in {name, f"{name}_{number}"}
                and contact.get("pintype") == typ)

    confirmed = []
    for net in root.findall("nets/net"):
        contacts = net.findall("node")
        if len(contacts) != 2:
            continue
        outs = [contact for contact in contacts if matches(contact, "3")]
        triggers = [contact for contact in contacts if matches(contact, "2")]
        if len(outs) == len(triggers) == 1 and outs[0].get("ref") != triggers[0].get("ref"):
            confirmed.append((outs[0].get("ref"), triggers[0].get("ref"), net.get("name")))
    if len(confirmed) != 1:
        return None

    driver, triggered, net = confirmed[0]
    result = {
        "code": "physical_timer_model_required",
        "detail": f"Physical LM555 timers: {driver}.3 (Q) is connected to {triggered}.2 (TR) in the XML.",
        "next_step": "Use this XML for inspection only. The ideal timer profile is not a physical LM555 model.",
        "output_ref": driver,
        "trigger_ref": triggered,
        "net": net,
        "cause": cause.diagnostic,
    }
    if missing := missing_lm324_power_contacts(root):
        labels = ", ".join(f"{row['reference']}.{pin}" for row in missing for pin in row["pins"])
        result["missing_power_contacts"] = missing
        result["detail"] += f" LM324 power contacts {labels} are absent from the exported nets."
        result["next_step"] += " Verify the amplifier power unit and re-export the schematic."
    return result


def check_rheostat_symbol(part, ref, symbol, lib_pins, declarations):
    """Require numbered stock passive contacts, not a guessed wiper."""
    if symbol != POT_SYMBOL:
        raise ValueError(f"{ref} requires the stock Device:R_Potentiometer symbol.")
    declared = {num: spec for (lib, name, num), spec in lib_pins.items() if (lib, name) == symbol}
    if declared != {n: ("passive", n) for n in POT_PINS}:
        raise ValueError(f"{ref} requires stock passive numbered pin declarations 1, 2 and 3.")
    if len(declarations) != 1:
        raise ValueError(f"{ref} requires one stock potentiometer declaration.")
    check_simulation_overrides(ref, (part, declarations[0]), allowed=POT_SIM_FIELDS)


BOUNDARY_FIELD = "C2D.PassiveBoundary"
BOUNDARY_ROLES = {"IN": "in", "OUT": "out", "GND": "return"}
BOUNDARY_LABELS = {"in": {"IN", "VIN"}, "out": {"OUT", "VOUT"}, "return": {"GND", "0"}}
BOUNDARY_SYMBOLS = {
    ("Connector", "Conn_01x01_Pin"): (r"J[0-9]+", "Pin_1"),
    ("Connector", "TestPoint"): (r"TP[0-9]+", "1"),
}


def passive_boundary(part, symbol, library, literal):
    """Accept only a declared, unloaded single-contact marker."""
    fields = part.findall(f"fields/field[@name='{BOUNDARY_FIELD}']")
    properties = part.findall(f"property[@name='{BOUNDARY_FIELD}']")
    if not fields and not properties:
        return None
    ref = part.get("ref", "")
    declaration = BOUNDARY_SYMBOLS.get(symbol)
    values = {field.get("value", field.text) for field in (*fields, *properties)}
    if (declaration is None or len(fields) > 1 or len(properties) > 1
            or len(values) != 1 or not values.issubset(BOUNDARY_ROLES)
            or not re.fullmatch(declaration[0], ref)):
        raise ValueError(f"{ref} requires a single explicit stock passive boundary declaration.")
    role = BOUNDARY_ROLES[values.pop()]
    name = declaration[1]
    pins = [(pin.get("num"), pin.get("type"), pin.get("name", ""))
            for lib in library for pin in lib.findall("pins/pin")]
    instance_pins = [pin.get("num") for pin in part.findall("units/unit/pins/pin")]
    if (len(library) != 1 or pins != [("1", "passive", name)]
            or (instance_pins and instance_pins != ["1"])
            or literal not in BOUNDARY_LABELS[role]):
        raise ValueError(f"{ref} requires an exact stock one-pin declaration and matching value label.")
    return role, name


def check_simulation_exclusion(ref, objects):
    """An explicit exclusion is not permission to select a circuit variant."""
    declared = [field for obj in objects
                for field in (*obj.findall("fields/field"), *obj.findall("property"))
                if field.get("name", "").strip().lower() == "exclude_from_sim"]
    for field in declared:
        values = [value.strip().lower() for value in (field.get("value"), field.text)
                  if value is not None]
        if len(field) or not values or any(x not in {"no", "false", "0"} for x in values):
            raise KiCadConversionBlocked(
                "simulation_exclusion", f"{ref} declares a simulation exclusion in the KiCad XML.",
                "Verify the intended circuit variant in KiCad and export its matching netlist. "
                "This XML is available for inspection only; no part was omitted or modeled.",
                reference=ref,
            )


def check_simulation_overrides(ref, objects, *, allowed=None):
    """Never replace explicit simulator settings with the visible BOM value."""
    allowed = allowed or {}
    for obj in objects:
        for field in (*obj.findall("fields/field"), *obj.findall("property")):
            name = field.get("name", "").strip()
            if not name.lower().startswith(("sim.", "spice_", "spice.")):
                continue
            values = [" ".join(value.split()) for value in (field.get("value"), field.text)
                      if value is not None]
            if len(field) or any(value and allowed.get(name) != value for value in values):
                hint = name[:64] + ("…" if len(name) > 64 else "")
                raise KiCadConversionBlocked(
                    "simulation_override", f"{ref} has an unsupported simulation override: {hint}.",
                    "Verify the intended simulator model and its pin mapping in KiCad. "
                    "Supply a supported, verified literal netlist rather than silently replacing the override.",
                    reference=ref, field=hint,
                )


def reject_boundary_overrides(root):
    for obj in (*root.findall("components/comp"), *root.findall("libparts/libpart")):
        for field in (*obj.findall("fields/field"), *obj.findall("property")):
            name = field.get("name", "").lower()
            value = (field.get("value") or field.text or "").strip()
            if name == "exclude_from_sim" and value.lower() not in {"no", "false", "0"}:
                raise ValueError("Passive boundaries cannot include parts declared excluded from simulation.")
            if name.startswith(("sim.", "spice_")) and value:
                raise ValueError("Passive boundaries cannot include simulation overrides or an external load.")


def check_boundary_passives(root, parts, symbols):
    """Corroborate the declared passive projection with the XML library and instance."""
    libraries = {}
    for item in root.findall("libparts/libpart"):
        libraries.setdefault((item.get("lib"), item.get("part")), []).append(item)
    for part in root.findall("components/comp"):
        ref = part.get("ref")
        if ref not in parts:
            continue
        matches = libraries.get(symbols[ref], [])
        pins = sorted((pin.get("num", ""), pin.get("type", ""))
                      for item in matches for pin in item.findall("pins/pin"))
        instance = sorted(pin.get("num", "") for pin in part.findall("units/unit/pins/pin"))
        if (len(matches) != 1 or pins != [("1", "passive"), ("2", "passive")]
                or (instance and instance != ["1", "2"])):
            raise ValueError(f"{ref} needs a corroborated stock two-passive-pin library declaration.")


def check_literal_pin_declarations(part, ref, declarations):
    """Corroborate explicit library/instance evidence before two-pin projection."""
    # Older typed XML may omit library and instance pin declarations. If
    # either is present, it must agree with the modeled numbered contacts.
    diode = ref.startswith("D")
    bad = False
    if declarations:
        blocks = [pins for declaration in declarations for pins in declaration.findall("pins")]
        entries = [(pin.get("num", ""), pin.get("type", ""), pin.get("name", ""))
                   for block in blocks for pin in block.findall("pin")]
        if diode:
            expected = [("1", "passive", "K"), ("2", "passive", "A")]
            bad = sorted(entries) != expected
        else:
            bad = sorted((number, role) for number, role, _ in entries) != [
                ("1", "passive"), ("2", "passive")]
        bad = bad or len(declarations) != 1 or len(blocks) != 1
    instance = part.findall("units/unit/pins")
    if instance:
        numbers = [pin.get("num", "") for block in instance for pin in block.findall("pin")]
        bad = bad or len(instance) != 1 or sorted(numbers) != ["1", "2"]
    if bad:
        detail = (f"{ref} requires KiCad pin 1 (K) and pin 2 (A); the explicit "
                  "library or instance declaration differs.") if diode else (
                  f"{ref} requires a matching two-passive-pin library and instance declaration.")
        raise KiCadConversionBlocked(
            "unsupported_literal_pins", detail,
            "Check the source symbol and all declared contacts in KiCad, then re-export the complete circuit. "
            "Do not omit additional pins to force a two-terminal model.",
            reference=ref,
        )


def read_kicad(data, *, custom_diodes=None, port_bindings=None):
    root = parse_kicad_xml(data)
    if root.tag != "export" or len(root.findall("design/sheet")) != 1:
        raise ValueError("Expected a single-sheet KiCad XML netlist.")

    if len(root.findall("components")) != 1 or len(root.findall("nets")) != 1:
        raise ValueError("Expected one KiCad component list and one net list.")
    validate_net_codes(root.findall("nets/net"))
    lib_pins = {}
    library_parts = {}
    for symbol in root.findall("libparts/libpart"):
        lib, kind = symbol.get("lib"), symbol.get("part")
        library_parts.setdefault((lib, kind), []).append(symbol)
        for pin in symbol.findall("pins/pin"):
            key = (lib, kind, pin.get("num"))
            # Ambiguous library declarations cannot corroborate an alias.
            lib_pins[key] = None if key in lib_pins else (pin.get("type"), pin.get("name", ""))
    parts, symbols, native_values = {}, {}, {}
    rheostat = None
    boundaries = {}
    for part in root.findall("components/comp"):
        ref = part.get("ref", "")
        ref_hint = ref[:64] + ("…" if len(ref) > 64 else "")
        sources = part.findall("libsource")
        if len(sources) > 1:
            raise KiCadConversionBlocked(
                "ambiguous_libsource", f"{ref_hint} has more than one direct KiCad library source.",
                "Verify the component in the source schematic and re-export with one library source.",
                reference=ref_hint,
            )
        symbol = sources[0] if sources else None
        library_symbol = (symbol.get("lib"), symbol.get("part")) if symbol is not None else (None, None)
        kind = library_symbol[1]
        values = part.findall("value")
        if len(values) > 1:
            raise KiCadConversionBlocked(
                "ambiguous_value", f"{ref_hint} has more than one direct KiCad value.",
                "Verify the component in the source schematic or BOM and re-export with one value.",
                reference=ref_hint,
            )
        if values and len(values[0]):
            raise KiCadConversionBlocked(
                "invalid_value", f"{ref_hint} has nested markup in its KiCad value.",
                "Verify the component in the source schematic or BOM and re-export with a plain value.",
                reference=ref_hint,
            )
        literal = (values[0].text or "").strip() if values else ""
        check_simulation_exclusion(ref_hint, (part, *library_parts.get(library_symbol, ())))
        if ref in parts or ref in boundaries:
            raise ValueError(f"Unsupported or duplicate KiCad reference: {ref}.")
        if (part.find(f"fields/field[@name='{BOUNDARY_FIELD}']") is not None
                or part.find(f"property[@name='{BOUNDARY_FIELD}']") is not None):
            lib, name = library_symbol
            library = [obj for obj in root.findall("libparts/libpart")
                       if (obj.get("lib"), obj.get("part")) == (lib, name)]
            check_simulation_overrides(ref_hint, (part, *library))
            decl = passive_boundary(part, library_symbol, library, literal)
            if (part.find("property[@name='dnp']") is not None
                    or any(decl[0] == role for role, *_ in boundaries.values())):
                raise ValueError(f"{ref} is unpopulated or duplicates a passive boundary role.")
            boundaries[ref] = (*decl, library_symbol)
            symbols[ref] = library_symbol
            continue
        if not re.fullmatch(r"(?:RV|[RCLOD])[0-9]+", ref):
            ref_hint = ref[:64] + ("…" if len(ref) > 64 else "")
            raise KiCadConversionBlocked(
                "unsupported_model", f"Unsupported KiCad component reference: {ref_hint}.",
                "Check whether the part has a matching supported model. Keep its designator and connections unchanged if no verified model exists.",
                reference=ref_hint,
            )
        if part.find("property[@name='dnp']") is not None:
            raise ValueError(f"Resolve the unpopulated component {ref} before conversion.")
        if not ref.startswith("RV"):
            # The stock ideal two-terminal passive declaration retains the
            # visible literal and numbered pin order. Parameters, alternate
            # model types and nonidentity pin maps are outside this profile.
            allowed = {"Sim.Device": ref[0], "Sim.Pins": "1=1 2=2"} if ref[0] in "RCL" else {}
            check_simulation_overrides(ref_hint, (part, *library_parts.get(library_symbol, ())), allowed=allowed)
        if ref.startswith("RV"):
            if rheostat is not None:
                raise ValueError("The KiCad RC profile supports one strapped potentiometer.")
            check_rheostat_symbol(part, ref, library_symbol, lib_pins,
                                  root.findall("libparts/libpart[@lib='Device'][@part='R_Potentiometer']"))
            native_values[ref] = literal
            literal = component_value(literal, ref, "R")
            rheostat = ref
        elif ref.startswith("O"):
            if kind != "IdealOpAmp" or literal != "IdealOpAmp":
                raise ValueError(f"{ref} requires an explicit IdealOpAmp symbol.")
            # Older typed XML may omit the library block; the contacts
            # below still have to prove all three roles. An explicit
            # declaration must not contradict that three-terminal model.
            declarations = library_parts.get(library_symbol, ())
            if declarations:
                expected = [("1", "output", ""), ("2", "input", "-"), ("3", "input", "+")]
                entries = declarations[0].findall("pins/pin")
                found = [(pin.get("num"), pin.get("type"), pin.get("name", "")) for pin in entries]
                if (len(declarations) != 1 or len(declarations[0].findall("pins")) != 1
                        or sorted(found, key=lambda pin: pin[0] or "") != expected):
                    extra_supply = len(declarations) == 1 and any(
                        number and number not in {"1", "2", "3"} and role == "power_in"
                        for number, role, _ in found
                    )
                    if extra_supply:
                        detail = (f"{ref} declares a supply pin outside the supported three-terminal "
                                  "ideal amplifier model. No DSP model was generated.")
                        next_step = ("Use the powered amplifier's actual model or choose a supported circuit. "
                                     "Do not remove supply pins to force conversion.")
                    else:
                        detail = f"{ref} has a library declaration inconsistent with the three-pin ideal amplifier."
                        next_step = ("Verify the source symbol and export only an explicit three-terminal "
                                     "ideal amplifier; do not omit supply pins.")
                    raise KiCadConversionBlocked(
                        "unsupported_ideal_amplifier_pins", detail, next_step, reference=ref,
                    )
            literal = None
        elif ref.startswith("D"):
            allowed = DIODE_MODELS.get((kind or "").removesuffix("_Small"), ())
            if custom_diodes and ref in custom_diodes:
                if kind not in ("D", "D_Small") or literal.lower() != custom_diodes[ref]:
                    raise ValueError(f"{ref} requires the explicit generic diode symbol and declared model.")
            elif literal.lower() not in allowed:
                raise KiCadConversionBlocked(
                    "unsupported_model", f"{ref} requires an explicit diode model compatible with its KiCad symbol.",
                    f"Check the declared diode model for {ref} against the design documentation; do not substitute a different diode to force conversion.",
                    reference=ref,
                )
        else:
            if kind not in (ref[0], ref[0] + "_Small"):
                raise KiCadConversionBlocked(
                    "unsupported_model", f"Unsupported KiCad symbol for {ref}.",
                    f"Confirm the symbol and its model in KiCad. If it has no supported equivalent, use the XML for inspection only.",
                    reference=ref,
                )
            native_values[ref] = literal
            literal = component_value(literal, ref, ref[0])
        parts[ref] = literal
        if symbol is not None:
            symbols[ref] = library_symbol

    if boundaries:
        if not parts or any(ref[0] not in "RCL" or ref == rheostat or symbols[ref][0] != "Device"
                            for ref in parts):
            raise ValueError("Passive boundaries support only stock literal R, C and L circuits.")
        reject_boundary_overrides(root)
        check_boundary_passives(root, parts, symbols)
    else:
        for part in root.findall("components/comp"):
            ref = part.get("ref")
            if ref in parts and ref != rheostat and ref[0] in "RCLD":
                check_literal_pin_declarations(part, ref, library_parts.get(symbols[ref], ()))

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

    # Validate numbered contacts before offering any choice of model ports.
    counts, pins = {}, {}
    for net in root.findall("nets/net"):
        name = net.get("name", "")
        if not name or name != name.strip() or name in counts or name.removeprefix("/").startswith("unconnected-"):
            raise ValueError(f"Ambiguous or unconnected KiCad net: {name}.")
        contacts = net.findall("node")
        if not contacts:
            raise ValueError(f"Open KiCad net: {name}.")
        counts[name] = len(contacts)
        for contact in contacts:
            ref, number = contact.get("ref"), contact.get("pin")
            key = (ref, number)
            if (ref not in parts and ref not in boundaries) or key in pins:
                raise ValueError(f"Unknown or duplicate KiCad pin: {ref}.{number}.")
            if ref in boundaries:
                if number != "1" or not matches_role(contact, ("passive", boundaries[ref][1])):
                    raise ValueError(f"{ref} requires exactly one stock passive contact.")
                counts[name] -= 1  # A marker cannot hide an open modeled net.
            elif ref == rheostat:
                if number not in POT_PINS or not matches_role(contact, ("passive", number)):
                    raise ValueError(f"Unrecognized potentiometer pin: {ref}.{number}.")
            elif ref.startswith("O"):
                role = {"1": ("output", ""), "2": ("input", "-"), "3": ("input", "+")}
                if number not in role or not matches_role(contact, role[number]):
                    raise ValueError(f"Unrecognized ideal amplifier pin: {ref}.{number}.")
            elif number not in ("1", "2") or contact.get("pintype") != "passive":
                raise ValueError(f"Expected two passive pins on {ref}.")
            elif ref.startswith("D") and not matches_role(contact, ("passive", {"1": "K", "2": "A"}[number])):
                raise ValueError(f"{ref} requires KiCad pin 1 (K) and pin 2 (A).")
            pins[key] = name
    for ref, literal in parts.items():
        numbers = POT_PINS if ref == rheostat or literal is None else ("1", "2")
        missing = [n for n in numbers if (ref, n) not in pins]
        if missing:
            contacts = ", ".join(f"{ref}.{n}" for n in missing)
            raise KiCadConversionBlocked(
                "missing_pin_contact", f"Missing KiCad pin contact: {contacts}.",
                f"Inspect {contacts} in the source schematic and confirm its intended net before exporting again; no wire was inferred.",
                reference=ref, pins=missing,
            )
    if rheostat:
        end1, wiper, end3 = (pins[rheostat,n] for n in POT_PINS)
        if end1 == end3 or wiper not in (end1,end3):
            raise ValueError(f"{rheostat} needs distinct end nets with pin 2 strapped to exactly one end.")
    for ref, literal in parts.items():
        if literal is not None and pins[ref,"1"] == pins[ref,"3" if ref == rheostat else "2"]:
            raise ValueError(f"{ref} has both ends on one node.")
    evidence = {}
    if boundaries:
        from_labels = {}
        for net, count in counts.items():
            if not count or not available_port(net):
                raise ValueError(f"Passive boundary circuit contains an isolated or powered net: {net}.")
            label = net.removeprefix("/")
            for role, labels in BOUNDARY_LABELS.items():
                if label.upper() in labels:
                    if label not in labels:
                        raise ValueError("Passive boundary role labels must use the documented uppercase spelling.")
                    if role in from_labels:
                        raise ValueError(f"Ambiguous passive boundary role: {role}.")
                    from_labels[role] = net
        if set(from_labels) != set(ROLE_NODES) or (port_bindings is not None and port_bindings != from_labels):
            raise ValueError("Passive boundaries require three unambiguous IN/VIN, OUT/VOUT and GND/0 nets.")
        for ref, (role, _pin_name, symbol) in boundaries.items():
            net = pins.get((ref, "1"))
            if net != from_labels[role]:
                raise ValueError(f"{ref}.1 does not match the declared passive boundary role.")
            evidence[role] = {"reference": ref, "pin": "1", "net": net,
                              "symbol": ":".join(symbol), "assumption": "unloaded"}
        chosen = from_labels
    else:
        chosen = choose_port_nets(counts,port_bindings)
    ports = {name: ROLE_NODES[role] for role,name in chosen.items()}
    for name,size in counts.items():
        if name not in ports and size < 2:
            contact, = (f"{ref}.{pin}" for (ref, pin), net in pins.items() if net == name)
            net_hint = name[:128] + ("…" if len(name) > 128 else "")
            raise KiCadConversionBlocked(
                "open_internal_net", f"Open KiCad net: {net_hint} lists only {contact}.",
                "Check the named net in KiCad for an intended contact or a legitimate no-connect before exporting again; do not join nets by guesswork.",
                net=net_hint, contact=contact,
            )
    nets = {name: ports.get(name,f"n{i}") for i,name in enumerate(counts)}

    lines, origins = [], []
    for ref, literal in parts.items():
        numbers = POT_PINS if ref == rheostat or literal is None else ("1", "2")
        labels = {n: pins[ref, n] for n in numbers}
        origin = {"kind": "kicad", "page": 1, "reference": ref, "pin_nets": labels}
        if ref in native_values:
            origin["value_label"] = native_values[ref]
        # Keep original pin numbers in the evidence. SPICE puts the anode first.
        order = ("2", "1") if ref.startswith("D") else numbers
        modeled_ref = ref
        if ref == rheostat:
            order = ("1", "3")
            modeled_ref = "VR" + ref[2:]
            origin["rheostat"] = {"wiper_pin": "2",
                                  "strap_pin": "1" if labels["2"] == labels["1"] else "3"}
        fields = [modeled_ref, *(nets[labels[n]] for n in order)]
        if literal is not None:
            fields.append(literal)
        lines.append(" ".join(fields))
        origins.append(origin)
    graph = parse_netlist("\n".join(lines))
    if rheostat:
        # Prevent accidentally treating the variable part as a fixed resistor
        # in an unrelated backend. This bridge qualifies the RC ladder only.
        from circuit2dsp.rc_ladder import ladder_source
        value = next(part["value"] for part in graph["components"] if part["kind"] == "vr")
        if not 1 <= value <= 1e7:
            raise ValueError(f"{rheostat} needs a total resistance from 1 ohm to 10 megohms.")
        ladder_source(graph)
    for part, origin in zip(graph["components"], origins, strict=True):
        part["origin"] = origin
    if evidence:
        graph["native_passive_boundaries"] = evidence
    if port_bindings is not None or evidence:
        graph["native_ports"] = {"bindings": chosen, "source_sha256": sha256(data).hexdigest()}
    return graph
