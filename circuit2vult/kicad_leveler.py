"""KiCad projection and local qualification of the behavioral leveler fixture."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

from circuit2dsp.kicad_spice import TITLE, is_kicad_style_spice

from .compressor_factory import NODE, OUTPUT, RECTIFIER
from .kicad import inspect_kicad_xml, parse_kicad_xml
from .kicad_timer_pair import annotations, units_match
from .memory_factory import compile_leveler, emit_leveler_c
from .schmitt_factory import MAX_BYTES

SCHEMATIC_LIMIT = 256 * 1024
PORTS = {"in": "input", "out": "output", "0": "return"}
REF = re.compile(r"(?:[BRC]|TP)[1-9][0-9]*", re.ASCII)
LEVELER_SHAPE = {"components": 10, "nets": 7, "pin_contacts": 17}


def project_xml(root, counts, *, shape=LEVELER_SHAPE, library="Fixture"):
    """Read bounded model rows and evidence from declared fixture contacts."""
    if counts != shape:
        raise ValueError(f"Expected {shape['components'] - 3} model devices and three explicit port contacts.")
    contacts, functions = {}, {}
    for net in root.findall("nets/net"):
        name = net.get("name")
        if not re.fullmatch(NODE, name, re.ASCII):
            raise ValueError("Use bare lower-case global nets and the literal return 0.")
        for contact in net.findall("node"):
            if contact.get("pintype") != "passive":
                raise ValueError("Unexpected contact type in the behavioral fixture.")
            identity = contact.get("ref"), contact.get("pin")
            contacts[identity] = name
            functions[identity] = contact.get("pinfunction", "")

    symbols = {}
    for symbol in root.findall("libparts/libpart"):
        key = symbol.get("lib"), symbol.get("part")
        if key[0] != library or key[1] not in {"B", "R", "C", "Port"}:
            continue
        if key in symbols or len(symbol.findall("pins")) != 1:
            raise ValueError("Duplicate or ambiguous fixture library pins.")
        entries = symbol.findall("pins/pin")
        pins = {p.get("num"): (p.get("name", ""), p.get("type")) for p in entries}
        wanted = ({"1": ("", "passive")} if key[1] == "Port" else
                  {"1": ("P", "passive"), "2": ("N", "passive")})
        if len(entries) != len(wanted) or pins != wanted:
            raise ValueError("Unexpected declared fixture library pin roles.")
        for spec in symbol.findall("fields/field") + symbol.findall("property"):
            if spec.get("name", "").strip().lower().startswith(("sim.", "spice_", "spice.")):
                raise ValueError("Library simulation model overrides are unsupported.")
        symbols[key] = pins
    native_ports, rows = {}, {}
    for part in root.findall("components/comp"):
        ref = part.get("ref")
        if not REF.fullmatch(ref):
            raise ValueError("Use unique numbered B, R, C and TP designators.")
        if len(part.findall("value")) != 1:
            raise ValueError(f"Missing or ambiguous value on {ref}.")
        value = part.findtext("value", "")
        prop_names = {p.get("name", "") for p in part.findall("property") + part.findall("fields/field")}
        model_names = {p for p in prop_names if p.strip().lower().startswith(("sim.", "spice_", "spice."))}
        is_port = ref.startswith("TP")
        excluded = {"dnp"} if is_port else {"dnp", "exclude_from_sim"}
        if any(p.strip().lower() in excluded for p in prop_names):
            raise ValueError(f"Do not omit or substitute {ref}.")
        libparts = part.findall("libsource")
        symbol = "Port" if is_port else ref[0]
        key = library, symbol
        if len(libparts) != 1 or (libparts[0].get("lib"), libparts[0].get("part")) != key or key not in symbols:
            raise ValueError(f"{ref} is not a declared fixture primitive.")
        expected = ["1"] if is_port else ["1", "2"]
        pin_nets = {pin: node for (r, pin), node in contacts.items() if r == ref}
        if not units_match(part, expected) or set(pin_nets) != set(expected):
            raise ValueError(f"Missing or extra pin contacts on {ref}.")
        for pin in expected:
            label = symbols[key][pin][0]
            allowed = {label, f"{label}_{pin}"} if label else {""}
            if functions[ref, pin] not in allowed:
                raise ValueError(f"Unexpected reported function of {ref}.{pin}.")
        if is_port:
            if value not in PORTS or value in native_ports or pin_nets["1"] != value or model_names:
                raise ValueError("Declare separate input, output and return contacts on in/out/0.")
            native_ports[value] = {"role": PORTS[value], "reference": ref, "pin": "1"}
            continue
        if ref.startswith("B"):
            if model_names != {"Sim.Device", "Sim.Params", "Sim.Pins"}:
                raise ValueError(f"{ref} requires the declared KiCad B-source fields.")
            def unique(field):
                fields, props = annotations(part, field)
                if len(fields) != 1 or props != fields:
                    raise ValueError(f"Ambiguous {ref} model field {field}.")
                return fields[0]
            if unique("Sim.Device") != "SPICE" or unique("Sim.Pins") != "1=+ 2=-":
                raise ValueError(f"Unsupported model or pin order on {ref}.")
            match = re.fullmatch(r'type="B" model="([^"\s]+)"', unique("Sim.Params"), re.ASCII)
            if not match:
                raise ValueError(f"Expected one bounded B-source expression on {ref}.")
            value = match[1]
        elif model_names:
            raise ValueError(f"Unexpected simulation override on {ref}.")
        if not re.fullmatch(r"[^\s]+", value, re.ASCII):
            raise ValueError(f"Expected one literal value on {ref}.")
        rows[ref.lower()] = (pin_nets["1"], pin_nets["2"], value.lower())

    if set(native_ports) != set(PORTS):
        raise ValueError("Declare separate input, output and return contacts.")
    rectifier_ports = [m[1] for _, _, v in rows.values() if (m := re.fullmatch(RECTIFIER, v, re.ASCII))]
    signed_ports = [(p, m[1]) for p, _, v in rows.values() if (m := re.fullmatch(OUTPUT, v, re.ASCII))]
    if rectifier_ports != ["in"] or signed_ports != [("out", "in")]:
        raise ValueError("The behavioral input and signed output must bind to in and out.")
    pin_nets = {ref: {} for ref, _ in contacts}
    for (ref, pin), net in contacts.items():
        pin_nets[ref][pin] = net
    return rows, {"ports": native_ports, **counts}, pin_nets


def kicad_dynamics_artifacts(data, *, label, library, shape, render, topology=None, manual_ports=False):
    """Project only the selected authored family; never run a CAD or SPICE tool."""
    root = parse_kicad_xml(data)
    candidates = root.findall("components/comp/libsource[@part='B']")
    if not any(source.get("lib") == library for source in candidates):
        return None
    if len(data) > SCHEMATIC_LIMIT:
        raise ValueError(f"Use a {label} XML export of up to 256 KiB.")
    if manual_ports:
        raise ValueError(f"This {label} binds its declared in/out/0 contacts; do not select alternate ports.")
    counts = inspect_kicad_xml(data) if topology is None else {
        key: topology[key] for key in ("components", "nets", "pin_contacts")
    }
    rows, evidence, pin_nets = project_xml(root, counts, shape=shape, library=library)
    canonical = (f"Circuit2DSP model projected from KiCad {label} XML\n" +
                 "\n".join(" ".join((ref, *fields)) for ref, fields in sorted(rows.items())) +
                 "\n.end\n").encode("ascii")
    # The bounded renderer runs its exact topology, expression and value checks.
    result = render(canonical)
    source_digest, model_digest = sha256(data).hexdigest(), result["source_sha256"]
    return {**result, "source_format": "kicad_xml", "source_sha256": source_digest,
            "source_evidence_scope": "exported_xml_only",
            "translated_netlist": canonical.decode("ascii"), "translated_netlist_sha256": model_digest,
            "native_topology": {**counts, "source_sha256": source_digest},
            "native_ports": evidence["ports"], "native_pin_nets": pin_nets}


def kicad_leveler_artifacts(data, *, topology=None, manual_ports=False):
    from .memory_upload import leveler_artifacts

    return kicad_dynamics_artifacts(data, label="leveler", library="Fixture", shape=LEVELER_SHAPE,
                                    render=leveler_artifacts, topology=topology, manual_ports=manual_ports)


def qualify(xml, spice):
    """Cross-check KiCad contact/model data against the exact exported SPICE text."""
    rows, evidence, _ = project_xml(parse_kicad_xml(xml), inspect_kicad_xml(xml))
    if not is_kicad_style_spice(spice) or len(spice) > MAX_BYTES:
        raise ValueError("Expected the exact KiCad SPICE netlist, up to 8 KiB.")
    lines = [line.strip() for line in spice.decode("ascii").splitlines() if line.strip()]
    if lines[0] != TITLE or lines[-1].lower() != ".end":
        raise ValueError("Expected one KiCad title and final .end.")
    actual = {}
    for line in lines[1:-1]:
        fields = line.lower().split()
        if len(fields) != 4 or fields[0] in actual:
            raise ValueError("KiCad SPICE rows must not contain directives or duplicates.")
        actual[fields[0]] = tuple(fields[1:])
    if actual != rows:
        raise ValueError("KiCad SPICE and native component contacts or model fields disagree.")
    return compile_leveler(spice), evidence


def export_pair(data, scratch):
    if re.search(rb"\(sheet\s", data):
        raise ValueError("Only single-sheet KiCad schematics are supported.")
    src = scratch / "input.kicad_sch"
    src.write_bytes(data)
    result = []
    for fmt, name in (("kicadxml", "leveler.xml"), ("spice", "leveler.cir")):
        try:
            completed = subprocess.run(
                ["kicad-cli", "sch", "export", "netlist", "--format", fmt, "-o", name, src.name],
                cwd=scratch, capture_output=True, check=True, timeout=30,
            )
        except FileNotFoundError as exc:
            raise ValueError("Install kicad-cli 10 to export the leveler.") from exc
        except subprocess.SubprocessError as exc:
            raise ValueError("KiCad could not export this schematic.") from exc
        if b"Warning:" in completed.stdout or b"Warning:" in completed.stderr:
            raise ValueError("KiCad reported export warnings; correct the schematic first.")
        with (scratch / name).open("rb") as stream:
            result.append(stream.read(SCHEMATIC_LIMIT + 1))
        if not 0 < len(result[-1]) <= SCHEMATIC_LIMIT:
            raise ValueError("KiCad export exceeds the local fixture limit.")
    return tuple(result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("schematic", type=Path, help="trusted, single-sheet .kicad_sch")
    parser.add_argument("out", type=Path, help="new output directory")
    args = parser.parse_args()
    try:
        if args.schematic.suffix.lower() != ".kicad_sch":
            raise ValueError("Choose a trusted local .kicad_sch file.")
        if args.out.exists() or args.out.is_symlink():
            raise ValueError("Choose a new output directory.")
        with args.schematic.open("rb") as stream:
            data = stream.read(SCHEMATIC_LIMIT + 1)
        if not 0 < len(data) <= SCHEMATIC_LIMIT:
            raise ValueError("Choose a KiCad schematic up to 256 KiB.")
        with TemporaryDirectory(prefix="c2d-kicad-leveler-") as tmp:
            xml, spice = export_pair(data, Path(tmp))
        model, topology = qualify(xml, spice)
        code = emit_leveler_c(model).encode("ascii")
        artifacts = {"leveler.xml": xml, "leveler.cir": spice, "leveler.c": code}
        checksums = {name: sha256(content).hexdigest() for name, content in artifacts.items()}
        report = {"scope": "native_kicad_behavioral_leveler", "topology": topology,
                  "schematic_sha256": sha256(data).hexdigest(), "sha256": checksums}
        artifacts["conversion.json"] = (json.dumps(report, indent=2) + "\n").encode("ascii")
        args.out.mkdir()
        created = []
        try:
            for name, content in artifacts.items():
                dest = args.out / name
                with dest.open("xb") as stream:
                    created.append(dest)
                    stream.write(content)
        except OSError:
            for dest in created:
                dest.unlink(missing_ok=True)
            args.out.rmdir()
            raise
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
