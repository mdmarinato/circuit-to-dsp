"""Inspect declared KiCad hierarchy without projecting a converter netlist."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
from xml.etree.ElementTree import tostring

from circuit2vult.kicad import parse_kicad_xml

_LIMIT = 10 * 1024**2
_SEGMENT = r"(?:[0-9a-f]{8}|[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})"
_INSTANCE = re.compile(r"/(?:" + _SEGMENT + r"/)*", re.IGNORECASE)
# Reviewed exact pinless mechanical identities from Len Popp Mixer2.
# Values are (instance value, declared footprint or None, exact exclusion).
_REVIEWED_MECHANICAL = {
    ("-lmp-synth", "HW_Screw_M3x0.50x6"): ("HW_Screw_M3x0.50x6", None, "exclude_from_board"),
    ("-lmp-synth", "HW_Standoff_F-F_11mm_M3x0.50"): ("HW_Standoff_F-F_11mm_M3x0.50", None, "exclude_from_board"),
    ("-lmp-holes", "MountingHole_PCB_M3"): ("MountingHole_M3", "-lmp-holes:MountingHole_PCB_3.2mm_M3", "exclude_from_bom"),
}


# Exact fresh KiCad 10.0.8 version-E exports of two pinned author sources.
# Only volatile export path/date text is normalized; all other XML retained.
_PINNED_PINLESS_EXPORTS = {
    "bd4646639a9744c9aa95e66012752b30d186a720b28704feb74f0714af63f7c3":
        ("Switches", frozenset(("A1", "H3", "H8"))),
    "4f349889164e2971af30571d02591e63ba226fbdaf70f72833b3e6b95c39ac69":
        ("Filter2", frozenset(("H103",))),
}


def _pinned_export_fingerprint(data):
    root = parse_kicad_xml(data)
    for name in ("source", "date"):
        nodes = root.findall("design/" + name)
        if len(nodes) != 1 or nodes[0].attrib or list(nodes[0]):
            raise ValueError("Expected exact volatile export metadata.")
        nodes[0].text = ""
    return sha256(tostring(root, encoding="utf-8")).hexdigest()


def _reviewed_mechanical_libraries(root):
    """Require unique exact pinless library identity, reference and footprint."""
    if len(root.findall("libparts")) != 1:
        return set()
    result = set()
    for identity, (_, footprint, _) in _REVIEWED_MECHANICAL.items():
        matches = [v for v in root.findall("libparts/libpart")
                   if (v.get("lib"), v.get("part")) == identity]
        if len(matches) != 1:
            continue
        lib = matches[0]
        fields = lib.findall('fields/field[@name="Footprint"]')
        value = lib.findall('fields/field[@name="Value"]')
        refs = lib.findall('fields/field[@name="Reference"]')
        if (len(fields) == len(value) == len(refs) == 1
                and (fields[0].text or None) == footprint
                and value[0].text == identity[1] and refs[0].text == "H"
                and not lib.findall(".//pin")
                and all(not list(v) and not v.attrib and not (v.text or "").strip()
                        for v in lib.findall("pins"))):
            result.add(identity)
    return result


def _reviewed_mechanical_instance(part, libraries, units, allowed):
    if len(libraries) != 1:
        return False
    identity = (libraries[0].get("lib"), libraries[0].get("part"))
    if identity not in allowed:
        return False
    value, footprint, flag = _REVIEWED_MECHANICAL[identity]
    flags = [v for v in part.findall("property") if v.get("name") in ("exclude_from_board", "exclude_from_bom")]
    footprints = part.findall("footprint")
    values = part.findall("value")
    return (re.fullmatch(r"H[1-9][0-9]*", part.get("ref", "")) is not None
            and len(values) == 1 and values[0].text == value
            and ((footprint is None and not footprints)
                 or (footprint is not None and len(footprints) == 1 and footprints[0].text == footprint))
            and len(flags) == 1 and flags[0].attrib == {"name": flag}
            and not list(flags[0]) and not (flags[0].text or "").strip()
            and len(part.findall("units")) == len(units) == 1 and units[0].get("name") == "A"
            and len(units[0]) == 1 and units[0][0].tag == "pins" and not len(units[0][0])
            and not units[0][0].attrib and not (units[0][0].text or "").strip())


def _token(value, label):
    if not value or len(value) > 512 or value != value.strip() or not value.isprintable():
        raise ValueError(f"Missing or invalid {label}.")
    return value


def _sheets(root):
    sheets = root.findall("design/sheet")
    if len(sheets) < 2:
        raise ValueError("Expected a hierarchical export.")
    paths, aliases = {}, set()
    for sheet in sheets:
        path = _token(sheet.get("tstamps"), "sheet ID path")
        name = _token(sheet.get("name"), "sheet display path")
        if not _INSTANCE.fullmatch(path) or path.lower() in aliases:
            raise ValueError("Invalid or duplicate sheet ID path.")
        aliases.add(path.lower())
        paths[path] = name
    if paths.get("/") != "/" or any(path.rsplit("/", 2)[0] + "/" not in paths
                                    for path in paths if path != "/"):
        raise ValueError("Missing root or ancestor sheet ID path.")
    return paths


def _component_binding(part, paths, allow_mounting_hole, allow_excluded_cable, reviewed_mechanical, pinned_refs=frozenset()):
    bindings = part.findall("sheetpath")
    if len(bindings) != 1:
        raise ValueError("Missing or duplicate component sheet binding.")
    binding = bindings[0]
    # KiCad 10 writes uuids here; some version-E exports use tstamps.
    ids = {binding.attrib[key] for key in ("uuids", "tstamps") if key in binding.attrib}
    if len(ids) != 1:
        raise ValueError("Missing or conflicting component sheet ID.")
    path = ids.pop()
    if path not in paths or binding.get("names") != paths[path]:
        raise ValueError("Unbound component sheet path.")
    units = part.findall("units/unit")
    libraries = part.findall("libsource")
    if (allow_mounting_hole and len(libraries) == 1
            and (libraries[0].get("lib"), libraries[0].get("part")) == ("Mechanical", "MountingHole")
            and len(part.findall("units")) == len(units) == 1 and units[0].get("name") == "A"
            and len(units[0]) == 1 and units[0][0].tag == "pins" and not len(units[0][0])):
        # A stock non-plated hole contributes a component, never a contact.
        # The net validator below will still refuse any reference to its pins.
        return path, set()
    # Only the reviewed Len Popp explicitly excluded cable symbol has this
    # pinless exception. It is a source/BOM position, never a net contact.
    exclusions = [prop for prop in part.findall("property")
                  if prop.get("name") == "exclude_from_board"]
    if (allow_excluded_cable and len(libraries) == 1
            and (libraries[0].get("lib"), libraries[0].get("part")) == ("-lmp-synth", "Cable_Eurorack_10")
            and part.findtext("value") == "Cable_Eurorack_10"
            and part.findtext("footprint") == "-lmp-misc:NoFootprint"
            and len(exclusions) == 1 and exclusions[0].attrib == {"name":"exclude_from_board"}
            and not list(exclusions[0])
            and re.fullmatch(r"A[1-9][0-9]*", part.get("ref", ""))
            and len(part.findall("units")) == len(units) == 1 and units[0].get("name") == "A"
            and len(units[0]) == 1 and units[0][0].tag == "pins" and not len(units[0][0])):
        return path, set()
    if _reviewed_mechanical_instance(part, libraries, units, reviewed_mechanical):
        # A declared pinless hardware/BOM position, never an electrical contact.
        # The normal net validator still rejects any contact tied to this ref.
        return path, set()
    if part.get("ref") in pinned_refs:
        # The caller can reach this only via a hard-coded exact full-export
        # fingerprint. Keep the BOM position and bind its sheet; never add a pin.
        flags = [v for v in part.findall("property") if v.get("name") in ("exclude_from_board", "exclude_from_bom")]
        if (len(flags) != 1 or flags[0].attrib != {"name": "exclude_from_board"} or list(flags[0])
                or (flags[0].text or "").strip()
                or len(part.findall("units")) != 1 or len(units) != 1 or units[0].get("name") != "A"
                or len(units[0]) != 1 or units[0][0].tag != "pins" or len(units[0][0])
                or units[0][0].attrib or (units[0][0].text or "").strip()):
            raise ValueError("Pinned reviewed position is not a pinless excluded BOM instance.")
        return path, set()
    resolved = set()
    for unit in units:
        pins = [_token(pin.get("num"), "unit pin") for pin in unit.findall("pins/pin")]
        if not pins or len(pins) != len(set(pins)):
            raise ValueError("Missing or duplicate declared unit pins.")
        resolved.update(pins)
    if not resolved:
        raise ValueError("Missing declared unit pins.")
    return path, resolved


def _inspect_hierarchy(data, *, pinned_review=False):
    if not 0 < len(data) <= _LIMIT:
        raise ValueError("Use KiCad XML up to 10 MiB.")
    pinned_refs = frozenset()
    if pinned_review:
        fingerprint = _pinned_export_fingerprint(data)
        if fingerprint not in _PINNED_PINLESS_EXPORTS:
            raise ValueError("Not an exact pinned reviewed hierarchy export.")
        _, pinned_refs = _PINNED_PINLESS_EXPORTS[fingerprint]
    root = parse_kicad_xml(data)
    if (root.tag != "export" or root.get("version") != "E"
            or any(len(root.findall(t)) != 1 for t in ("design", "components", "nets"))):
        raise ValueError("Expected a KiCad version E XML export.")
    parts, nets = root.findall("components/comp"), root.findall("nets/net")
    if not parts or not nets:
        raise ValueError("Expected populated components and nets; no missing wiring inferred.")
    paths = _sheets(root)
    holes = [lib for lib in root.findall("libparts/libpart")
             if (lib.get("lib"), lib.get("part")) == ("Mechanical", "MountingHole")]
    allow_mounting_hole = (len(root.findall("libparts")) == len(holes) == 1
                           and all(not len(pins) for pins in holes[0].findall("pins")))
    cables = [lib for lib in root.findall("libparts/libpart")
              if (lib.get("lib"), lib.get("part")) == ("-lmp-synth", "Cable_Eurorack_10")]
    allow_excluded_cable = (
        len(root.findall("libparts")) == len(cables) == 1
        and all(not len(pins) for pins in cables[0].findall("pins"))
        and len(cables[0].findall('fields/field[@name="Footprint"]')) == 1
        and cables[0].findtext('fields/field[@name="Footprint"]') == "-lmp-misc:NoFootprint"
    )
    reviewed_mechanical = _reviewed_mechanical_libraries(root)
    refs = {}
    for part in parts:
        ref = _token(part.get("ref"), "component reference")
        if ref.casefold() in refs:
            raise ValueError("Ambiguous repeated component reference.")
        path, pins = _component_binding(part, paths, allow_mounting_hole, allow_excluded_cable, reviewed_mechanical, pinned_refs)
        refs[ref.casefold()] = (ref, path, pins)
    codes, used, rows = set(), set(), []
    for net in nets:
        code, name = _token(net.get("code"), "net code"), _token(net.get("name"), "net name")
        if not re.fullmatch(r"[1-9][0-9]{0,9}", code) or code in codes:
            raise ValueError("Invalid or duplicate net code.")
        codes.add(code)
        contacts, instances = [], set()
        for row in net.findall("node"):
            ref, pin = _token(row.get("ref"), "contact reference"), _token(row.get("pin"), "contact pin")
            target = refs.get(ref.casefold())
            if not target or ref != target[0] or pin not in target[2] or (ref, pin) in used:
                raise ValueError("Unbound, undeclared or duplicate net contact.")
            used.add((ref, pin))
            instances.add(target[1])
            contacts.append({"ref": ref, "pin": pin, "sheet_id": target[1]})
        if not contacts:
            raise ValueError("Empty declared net.")
        rows.append({"code": code, "name": name, "cross_instance": len(instances) > 1, "contacts": contacts})
    topology = {"scope": "hierarchical_topology_only", "source_sha256": sha256(data).hexdigest(),
            "sheets": [{"id": i, "display_name": n} for i, n in paths.items()],
            "components": len(refs),
            "component_instances": [{"ref": ref, "sheet_id": path} for ref, path, _ in refs.values()],
            "net_count": len(rows), "pin_contacts": len(used), "nets": rows,
            "repeated_net_name_groups": sum(n > 1 for n in Counter(x["name"] for x in rows).values())}


    declared = {(ref, pin) for ref, _, pins in refs.values() for pin in pins}
    pinless = sorted(ref for ref, _, pins in refs.values() if not pins)
    return topology, declared, used, pinless


def inspect_hierarchy(data):
    return _inspect_hierarchy(data)[0]


def inspect_hierarchy_with_coverage(data):
    """Count declared active-unit contact identities absent from the net rows.

    The graph inspector validates all present contacts first. An absent pin
    could be intentionally unconnected, omitted by export, or lost wiring;
    this audit never infers that distinction or certifies the physical source.
    """
    return _coverage(_inspect_hierarchy(data))


def _coverage(result):
    topology, declared, observed, pinless = result
    missing = sorted(declared - observed)
    return topology, {
        "scope": "hierarchical_declared_contact_coverage_only",
        "source_sha256": topology["source_sha256"],
        "sheet_count": len(topology["sheets"]),
        "components": topology["components"],
        "net_count": topology["net_count"],
        "cross_instance_net_count": sum(row["cross_instance"] for row in topology["nets"]),
        "declared_contact_count": len(declared),
        "pinless_component_refs": pinless,
        "observed_contact_count": len(observed),
        "absent_declared_contacts": [{"ref": ref, "pin": pin} for ref, pin in missing],
        "all_declared_contacts_represented": not missing,
        "source_certified": False,
        "physical_fidelity": "not_run",
    }


def inspect_pinned_reviewed_hierarchy(data):
    """Opt-in exact source-derived topology audit, not source certification.

    The default hierarchy inspector and PCB comparator retain their prior
    strict policy. No arbitrary caller-supplied reference exception.
    """
    topology, coverage = _coverage(_inspect_hierarchy(data, pinned_review=True))
    fingerprint = _pinned_export_fingerprint(data)
    name, refs = _PINNED_PINLESS_EXPORTS[fingerprint]
    coverage.update(scope="exact_pinned_reviewed_hierarchy_contact_coverage_only",
                    reviewed_source=name, normalized_export_sha256=fingerprint,
                    reviewed_pinless_refs=sorted(refs), default_gate_unchanged=True)
    return topology, coverage


def audit_hierarchy_contact_coverage(data):
    return inspect_hierarchy_with_coverage(data)[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("xml", type=Path, help="Populated version E KiCad XML netlist")
    parser.add_argument("--contact-coverage", action="store_true",
                        help="Report declared versus observed contact identities, not source certification.")
    args = parser.parse_args()
    try:
        with args.xml.open("rb") as file:
            raw = file.read(_LIMIT + 1)
            report = (audit_hierarchy_contact_coverage(raw) if args.contact_coverage
                      else inspect_hierarchy(raw))
    except (ValueError, OSError) as exc:
        parser.exit(1, f"Inspection refused: {exc}\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
