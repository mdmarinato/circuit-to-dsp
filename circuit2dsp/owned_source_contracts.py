"""Pinned complete graphs of the repository's own ideal KiCad test designs.

These are authored educational fixtures, not measured physical devices.
"""
from hashlib import sha256
from pathlib import Path

from circuit2vult.kicad import parse_kicad_xml, read_kicad

# Independent expected component labels and numbered contact partitions. The
# ideal op-amp has precisely the three pins declared in the authored symbol;
# no physical supply terminals or a real device model are implied.
OWNED = {
    "rc-low-pass": ("rc", "84114d8692e8126f08c2bbd75557f4feb526c21ec626d16577007451837fef9c",
                    {"R1": "10k", "C1": "100n"},
                    {"/IN": ("R1.1",), "/OUT": ("R1.2", "C1.1"), "/GND": ("C1.2",)}),
    "rc-high-pass": ("high_pass", "66a62e3662d97ce5be1ae479ff1e64c59208fb90b63652b337030a7f0996c375",
                     {"R1": "10k", "C1": "100n"},
                     {"/IN": ("C1.1",), "/OUT": ("C1.2", "R1.1"), "/GND": ("R1.2",)}),
    "rlc-low-pass": ("series_rlc", "25d3031934a37d2cb0917b667ece14cca1775da8f84571fb49c04f2c4775696e",
                     {"R1": "300", "L1": "100m", "C1": "100n"},
                     {"/IN": ("R1.1",), "Net-(L1-Pad1)": ("R1.2", "L1.1"),
                      "/OUT": ("L1.2", "C1.1"), "/GND": ("C1.2",)}),
    "sallen-key": ("sallen_key", "cb8cb5d39964261fa5eadc110351f63ba0e09f601bd1cfccd1c717db65fea87b",
                   {"R1": "10k", "R2": "10k", "C1": "20n", "C2": "5n", "O1": "IdealOpAmp"},
                   {"/IN": ("R1.1",), "Net-(C1-Pad1)": ("R1.2", "R2.1", "C1.1"),
                    "Net-(O1-+)": ("R2.2", "C2.1", "O1.3"),
                    "/OUT": ("C1.2", "O1.1", "O1.2"), "/GND": ("C2.2",)}),
    "diode-clipper": ("diode_clipper", "6aec89a853c9957a69418d60eea057aa81db7a008bef507bf403f839c442ce94",
                      {"R1": "4k7", "R2": "47k", "D1": "DSI", "D2": "DSI"},
                      {"IN": ("R1.1",), "/OUT": ("R1.2", "R2.1", "D1.2", "D2.1"),
                       "/GND": ("R2.2", "D1.1", "D2.2")}),
}
PROFILE = "owned-ideal-kicad-v1"
_PIN_SPECS = {
    "R": {"1": ("", "passive"), "2": ("", "passive")},
    "C": {"1": ("", "passive"), "2": ("", "passive")},
    "L": {"1": ("", "passive"), "2": ("", "passive")},
    "D": {"1": ("K", "passive"), "2": ("A", "passive")},
    "IdealOpAmp": {"1": ("", "output"), "2": ("-", "input"), "3": ("+", "input")},
}


def _symbol(ref):
    return "IdealOpAmp" if ref.startswith("O") else ref[0]


def verify_owned_xml(circuit_id, xml_data):
    """Check every component, library and unit pin, exact connected net and pin role."""
    _, _, values, nets = OWNED[circuit_id]
    source = parse_kicad_xml(xml_data)
    if (source.tag != "export" or len(source.findall("design/sheet")) != 1
            or any(len(source.findall(section)) != 1 for section in ("components","libparts","nets"))):
        raise ValueError("Expected one complete authored single-sheet source graph.")
    parts = source.findall("components/comp")
    if len(parts) != len(values) or {p.get("ref") for p in parts} != set(values):
        raise ValueError("Source component population differs.")
    needed = {_symbol(ref) for ref in values}
    libparts = source.findall("libparts/libpart")
    if len(libparts) != len(needed) or {p.get("part") for p in libparts} != needed:
        raise ValueError("Source library symbol inventory differs.")
    for symbol in libparts:
        spec = _PIN_SPECS[symbol.get("part")]
        pins = symbol.findall("pins/pin")
        if (symbol.get("lib") != "Fixture" or len(pins) != len(spec)
                or {p.get("num"): (p.get("name",""),p.get("type")) for p in pins} != spec):
            raise ValueError("Source library contact definition differs.")
    for part in parts:
        ref = part.get("ref")
        spec = _PIN_SPECS[_symbol(ref)]
        library = part.findall("libsource")
        units = part.findall("units/unit")
        if (len(part.findall("value")) != 1 or part.findtext("value") != values[ref]
                or len(library) != 1 or (library[0].get("lib"),library[0].get("part")) != ("Fixture",_symbol(ref))
                or len(units) != 1 or units[0].get("name") != "A"
                or len(units[0].findall("pins/pin")) != len(spec)
                or {p.get("num") for p in units[0].findall("pins/pin")} != set(spec)):
            raise ValueError("Source component value, symbol or complete unit pins differ.")
    actual, seen = {}, set()
    for net in source.findall("nets/net"):
        name = net.get("name")
        if name in actual:
            raise ValueError("Duplicate source net.")
        actual[name] = set()
        for pin in net.findall("node"):
            ref, number = pin.get("ref"), pin.get("pin")
            identity = f"{ref}.{number}"
            if (identity in seen or ref not in values or number not in _PIN_SPECS[_symbol(ref)]
                    or pin.get("pintype") != _PIN_SPECS[_symbol(ref)][number][1]):
                raise ValueError("Unknown, duplicate or contradictory source contact.")
            seen.add(identity)
            actual[name].add(identity)
    if actual != {name:set(group) for name,group in nets.items()}:
        raise ValueError("Full source pin partition differs.")
    if seen != {f"{ref}.{p}" for ref in values for p in _PIN_SPECS[_symbol(ref)]}:
        raise ValueError("Source contact inventory incomplete.")
    # Production reader independently validates the mapped pin semantics,
    # simulation overrides and all component models before graph comparison.
    return read_kicad(xml_data)


def verify_owned_record(record, root):
    from circuit2dsp.circuit_graph import parse_netlist
    from circuit2vult.automatic import compare_graphs
    id = record.get("id")
    if id not in OWNED:
        raise ValueError("Unrecognized authored complete source.")
    stem, digest, _, _ = OWNED[id]
    path = f"fixtures/kicad/{stem}.kicad_sch"
    contract = record["source_completeness"]
    if record.get("source_asset") != path or record.get("source_revision", {}).get("sha256") != digest:
        raise ValueError("Authored source proof requires its pinned native document.")
    root = Path(root).resolve()
    source = (root / path).resolve()
    if not source.is_relative_to(root / "fixtures" / "kicad") or sha256(source.read_bytes()).hexdigest() != digest:
        raise ValueError("Authored native source identity changed.")
    fixture = f"fixtures/kicad/complete-{stem}-contacts.xml"
    witness = (root / fixture).resolve()
    if contract.get("contact_fixture") != fixture or not witness.is_relative_to(root / "fixtures" / "kicad"):
        raise ValueError("Authored full-contact fixture missing or invalid.")
    xml_data = witness.read_bytes()
    if sha256(xml_data).hexdigest() != contract.get("contact_fixture_sha256"):
        raise ValueError("Authored contact fixture digest differs.")
    graph = verify_owned_xml(id, xml_data)
    compare_graphs(graph, parse_netlist(record["studio"]["netlist"]))
    return "source_graph_verified"
