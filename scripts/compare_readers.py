"""Compare two vector PDF readers on the bundled KiCad fixtures without exporting models."""

import hashlib
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from circuit2dsp.converter import PdfImportError
from circuit2vult.automatic import compare_graphs, read_design, read_graph

FIXTURES = ROOT / "fixtures" / "kicad"
CONTROLS = {"high_pass_open", "series_rlc_joined", "sallen_key_swapped"}
KINDS = {"r": "resistor", "c": "capacitor", "l": "inductor", "o": "op-amp"}


def compare(path, candidate):
    """Only the native graph has a pin mapping. Keep the second reader's evidence separate."""
    design = path.stem.removesuffix("_no_popups").removesuffix("_mono")
    control = design in CONTROLS
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    parts = sorted((p.refdes.upper(), p.kind, p.value, len(p.pins)) for p in candidate.parts)
    labels = {label.lower() for net in candidate.nets for label in (net.name, *net.aliases)}
    if "gnd" in labels:
        labels.add("0")
    external = {
        "parts": parts,
        "pin_nets": [[p.refdes, q.number, q.net] for p in candidate.parts for q in p.pins],
        "missing_ports": sorted({"in", "out", "0"} - labels),
        "notes": [w.text for w in candidate.warnings],
        "inventory_match": None,
        "pin_graph": "unverified",
    }
    reference = None
    if not control:
        source = path.with_name(design + ".kicad_sch")
        reference, _ = read_design(source, source.read_bytes())
        expected = sorted((p["id"].upper(), KINDS[p["kind"]], p["literal"] or "", len(p["pins"]))
                          for p in reference["components"])
        external["inventory_match"] = parts == expected

    native = check_native(path, data, digest, reference)
    return {"sha256": digest, "control": control, "circuit2dsp": native, "schematic_netlist": external}


def check_native(path, data, digest, reference):
    try:
        graph, _ = read_graph(path, data, digest)
    except PdfImportError as exc:
        return {"status": "rejected", "reason": str(exc)}
    if reference is None:
        return {"status": "accepted_control"}
    try:
        compare_graphs(graph, reference)
    except ValueError as exc:
        return {"status": "mismatch", "reason": str(exc)}
    return {"status": "matched"}


def main():
    # The pinned reader removes older Windows app caches when this variable is set.
    os.environ.pop("LOCALAPPDATA", None)
    try:
        from schematic_netlist.circuit import build_circuit
        from schematic_netlist.netlist import extract_design
    except ImportError as exc:
        sys.exit(f"See docs/reader-study.md for the optional reader. {exc}")

    cases = {path.name: compare(path, build_circuit(extract_design(str(path), workers=1)))
             for path in sorted(FIXTURES.glob("*.pdf"))}
    passed = bool(cases) and all(
        case["circuit2dsp"]["status"] == ("rejected" if case["control"] else "matched")
        for case in cases.values()
    )
    print(json.dumps({"native_passed": passed, "cases": cases}, indent=2))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
