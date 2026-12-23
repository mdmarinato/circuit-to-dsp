"""Translate an explicitly annotated KiCad drive without inferring circuit models."""

import hashlib
import re
from xml.etree import ElementTree

from circuit2dsp.circuit_graph import component_statement
from .drive_upload import drive_artifacts
from .kicad import inspect_kicad_xml, read_kicad

FIELDS = {"C2DSP_IS", "C2DSP_N"}


def drive_kicad_artifacts(data, *, topology=None):
    """Return None for ordinary KiCad XML, and fail closed on marked circuits."""
    if topology is None:
        topology = inspect_kicad_xml(data)
    root = ElementTree.fromstring(data.decode("utf-8-sig"))
    parts = root.findall("components/comp")
    if not any(x.get("name") in FIELDS for p in parts
               for x in (*p.findall("fields/field"), *p.findall("property"))):
        return None
    if len(parts) != 3:
        raise ValueError("The native drive profile supports one resistor and two diodes only.")
    values, refs = [], {}
    for part in parts:
        ref = part.attrib["ref"]
        field_entries = [(f.get("name"),(f.text or "").strip()) for f in part.findall("fields/field")]
        prop_entries = [(f.get("name"),(f.get("value") or "").strip()) for f in part.findall("property")]
        if any((key or "").lower().startswith(("sim.", "spice_"))
               for key,_ in field_entries+prop_entries):
            raise ValueError("Remove alternate simulator model fields before using the explicit native drive profile.")
        if not ref.startswith("D"):
            if any(key in FIELDS for key,_ in field_entries+prop_entries):
                raise ValueError("Set C2DSP_IS and C2DSP_N only on the two diode symbols.")
            continue
        fields = dict((k,v) for k,v in field_entries if k in FIELDS)
        props = dict((k,v) for k,v in prop_entries if k in FIELDS)
        if (fields.keys() != FIELDS or sum(k in FIELDS for k,_ in field_entries) != 2
                or sum(k in FIELDS for k,_ in prop_entries) != len(props)
                or any(fields.get(k)!=v for k,v in props.items())):
            raise ValueError(f"Set unambiguous C2DSP_IS and C2DSP_N fields on {ref}.")
        name = (part.findtext("value") or "").strip().lower()
        if not re.fullmatch(r"[a-z0-9_]+",name) or not all(
                re.fullmatch(r"[0-9.eE+\-numk]+",n) for n in fields.values()):
            raise ValueError("Use a simple model name and literal diode parameters.")
        refs[ref] = name
        values.append((name,fields["C2DSP_IS"],fields["C2DSP_N"]))
    if len(refs)!=2 or len(set(values))!=1:
        raise ValueError("Use the same explicit model name and parameters on both diodes.")
    graph = read_kicad(data,custom_diodes=refs)
    name,isat,emission = values[0]
    netlist = "\n".join(["Native KiCad diode drive; literal model only",
                        *(component_statement(part) for part in graph["components"]),
                        f".model {name} D(IS={isat} N={emission})",".end",""])
    result = drive_artifacts(netlist.encode("ascii"))
    result["native_topology"] = topology
    result["translated_netlist_sha256"] = result["source_sha256"]
    result["source_sha256"] = hashlib.sha256(data).hexdigest()
    result["translated_netlist"] = netlist
    result["source_format"] = "kicad_xml"
    result["native_pin_nets"] = {part["origin"]["reference"]:part["origin"]["pin_nets"]
                                  for part in graph["components"]}
    return result


def main():
    """Local-only KiCad exporter; the upload handler never takes this path."""
    import argparse
    import base64
    import json
    from pathlib import Path
    from .kicad import export_xml

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="local KiCad schematic or already exported XML")
    parser.add_argument("output", type=Path, help="new directory; never replaces an existing path")
    args = parser.parse_args()
    try:
        suffix = args.input.suffix.lower()
        limit = 10*1024*1024
        if suffix not in (".xml", ".kicad_sch"):
            raise ValueError("Use a .kicad_sch or .xml file.")
        if args.output.exists():
            raise ValueError("Use a new output directory.")
        with args.input.open("rb") as file:
            original = file.read(limit+1)
        if not 0 < len(original) <= limit:
            raise ValueError("Use a KiCad file of up to 10 MB.")
        xml = export_xml(original) if suffix == ".kicad_sch" else original
        if not 0 < len(xml) <= limit:
            raise ValueError("Expected an XML export of up to 10 MB.")
        result = drive_kicad_artifacts(xml)
        if result is None:
            raise ValueError("This drive needs explicit C2DSP_IS and C2DSP_N symbol fields.")
        if suffix == ".kicad_sch":
            result["original_schematic_sha256"] = hashlib.sha256(original).hexdigest()
        outputs = {
            "exported-netlist.xml":xml,
            "recognized-drive.cir":result.pop("translated_netlist").encode("ascii"),
            "diode-drive.c":result.pop("c_source").encode("ascii"),
            "dry.wav":base64.b64decode(result.pop("dry_wav"),validate=True),
            "wet.wav":base64.b64decode(result.pop("wav"),validate=True),
            "conversion.json":json.dumps(result,indent=2).encode("utf-8"),
        }
        args.output.mkdir()
        for name,payload in outputs.items():
            with (args.output/name).open("xb") as file:
                file.write(payload)
    except (ValueError,OSError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
