"""Audit the bundled KiCad XML imports and vector PDFs against OrCAD PCB II exports."""

from collections import defaultdict
from hashlib import sha256
import math
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from circuit2dsp.circuit_graph import parse_netlist
from circuit2vult.kicad_drive import drive_kicad_artifacts
from circuit2vult.kicad_compressor import kicad_compressor_artifacts
from circuit2vult.kicad_leveler import kicad_leveler_artifacts
from circuit2vult.kicad_timer_pair import timer_pair_kicad_artifacts
from circuit2dsp.converter import analyze_graph, pdf_circuit_graph
from circuit2vult.kicad import export_xml, read_kicad


# Graph order is SPICE order. Each pair gives the role and its KiCad pin number.
PASSIVE = (("1", "1"), ("2", "2"))
PINS = {
    "D": (("anode", "2"), ("cathode", "1")),
    "O": (("out", "1"), ("minus", "2"), ("plus", "3")),
}
PORTS = {"IN": "in", "OUT": "out", "GND": "0"}
DYNAMICS = {
    "feedforward_compressor": (kicad_compressor_artifacts, 15),
    "two_reservoir_leveler": (kicad_leveler_artifacts, 17),
}
FIXTURE_TESTPOINTS = {"TP1": "in", "TP2": "out", "TP3": "0"}


def read_orcad(text, *, timer_pair=False, behavioral=False):
    """Read only the simple single-token fields in the trusted fixture exports."""
    lines = text.strip().splitlines()
    if not lines or not lines[0].startswith("( { EESchema Netlist ") or lines[-2:] != [")", "*"]:
        raise ValueError("Incomplete OrCAD PCB II export.")
    pattern = (r"(?:TP|[BRC])\d+" if behavioral else
               r"[RCUV]\d+" if timer_pair else r"(?:RV|[RCLOD])\d+")
    parts = {}
    ref = None
    for line in lines[1:-2]:
        fields = line.split()
        if ref is None and len(fields) == 5 and fields[0] == "(":
            ref, value = fields[-2:]
            if ref in parts or not re.fullmatch(pattern, ref):
                raise ValueError(f"Unexpected or duplicate reference {ref}.")
            pins = {}
            parts[ref] = (value, pins)
        elif ref and fields == [")"]:
            expected = ({"1"} if behavioral and ref.startswith("TP") else
                        set("123456") if timer_pair and ref.startswith("U") else
                        set("123") if ref.startswith("RV") else
                        {number for _, number in PINS.get(ref[0], PASSIVE)})
            if set(pins) != expected:
                raise ValueError(f"Unexpected pin set on {ref}.")
            ref = None
        elif ref and len(fields) == 4 and fields[0] == "(" and fields[-1] == ")":
            number, net = fields[1:3]
            if number in pins:
                raise ValueError(f"Duplicate pin {ref}.{number}.")
            pins[number] = net
        else:
            raise ValueError(f"Unexpected OrCAD record {line!r}.")
    if ref or not parts:
        raise ValueError("Incomplete OrCAD component list.")
    return parts


def include_fixture_testpoints(data):
    """Toggle only the three authored testpoints' board flags in the audit copy."""
    seen, result = set(), []
    for line in data.splitlines(keepends=True):
        match = re.search(rb'\(property "Reference" "(TP[123])" ', line)
        if match and re.match(rb'\s*\(symbol \(lib_id "(?:Fixture|C2DSP_Compressor):Port"\)', line):
            ref = match[1].decode("ascii")
            if ref in seen or line.count(b"(on_board no)") != 1:
                raise ValueError("Expected one board exclusion for each fixture testpoint.")
            seen.add(ref)
            line = line.replace(b"(on_board no)", b"(on_board yes)", 1)
        result.append(line)
    if seen != set(FIXTURE_TESTPOINTS):
        raise ValueError("Expected three authored testpoints for the OrCAD pin audit.")
    return b"".join(result)


def export_orcad(data, *, timer_pair=False, behavioral=False):
    with TemporaryDirectory() as tmp:
        source = Path(tmp) / "input.kicad_sch"
        source.write_bytes(include_fixture_testpoints(data) if behavioral else data)
        subprocess.run(
            ["kicad-cli", "sch", "export", "netlist", "--format", "orcadpcb2",
             "-o", "circuit.net", source.name],
            cwd=tmp, capture_output=True, check=True, timeout=30,
        )
        return read_orcad((Path(tmp) / "circuit.net").read_text(), timer_pair=timer_pair,
                          behavioral=behavioral)


def matches_value(part, label):
    if part["kind"] == "o":
        return label == "IdealOpAmp" and part["literal"] is None and part["value"] is None
    if part["kind"] == "d":
        return label.lower() == part["literal"] and part["value"] is None
    # Keep this fixture-scale conversion independent of the netlist normalizer.
    literal = re.sub(r"^(\d+)k(\d+)$", r"\1.\2k", label)
    match = re.fullmatch(r"(\d+(?:\.\d+)?)([kmn]?)", literal)
    if not match or literal != part["literal"] or part["value"] is None:
        return False
    exponent = {"": 0, "k": 3, "m": -3, "n": -9}[match[2]]
    return math.isclose(part["value"], float(f"{match[1]}e{exponent}"), rel_tol=1e-12, abs_tol=0)


def compare(graph, reference, *, native=False):
    parts = graph["components"]
    def reference_name(part):
        return part["origin"]["reference"] if native else part["id"].upper()
    if len(parts) != len(reference) or {reference_name(p) for p in parts} != set(reference):
        raise ValueError("Component identifiers differ from OrCAD.")
    expected, actual = defaultdict(set), defaultdict(set)
    for part in parts:
        ref = reference_name(part)
        label, pins = reference[ref]
        is_rheostat = ref.startswith("RV")
        if part["kind"] != ("vr" if is_rheostat else ref[0].lower()) or not matches_value(part, label):
            raise ValueError(f"{ref} value or model differs from OrCAD ({label}).")
        if native and part["origin"]["pin_nets"] != pins:
            raise ValueError(f"{ref} original pin names differ from OrCAD.")
        roles = (("1", "1"), ("2", "3")) if is_rheostat else PINS.get(ref[0], PASSIVE)
        for pin, (role, number) in zip(part["pins"], roles, strict=True):
            terminal = f"{ref}.{number}"
            if pin["role"] != role:
                raise ValueError(f"Wrong role for {terminal}, expected {role}.")
            expected[pins[number]].add(terminal)
            actual[pin["node"]].add(terminal)
        if is_rheostat:
            strap = part["origin"]["rheostat"]
            attached = [n for n in ("1", "3") if pins["2"] == pins[n]]
            if attached != [strap["strap_pin"]] or strap["wiper_pin"] != "2":
                raise ValueError(f"{ref} wiper bridge differs from OrCAD.")
            expected[pins["2"]].add(f"{ref}.2")
            actual[part["pins"][("1", "3").index(attached[0])]["node"]].add(f"{ref}.2")

    # Compare whole sets of terminals. Internal labels may change, ports may not.
    def groups(nets, ports):
        return {(ports.get(node), tuple(sorted(pins))) for node, pins in nets.items()}

    labels = {net: PORTS.get(net.removeprefix("/")) for net in expected}
    if not set(PORTS.values()) <= set(labels.values()):
        raise ValueError("Missing OrCAD port.")
    wanted = groups(expected, labels)
    found = groups(actual, {node: node for node in PORTS.values()})
    if wanted != found:
        raise ValueError(f"Pin connectivity differs. Missing {wanted - found}, unexpected {found - wanted}.")


def require_rejection(reason, reader, *args):
    try:
        reader(*args)
    except ValueError as exc:
        if reason in str(exc):
            return
        raise
    raise ValueError(f"{reader.__name__} accepted a broken control.")


def compare_behavioral(model, reference, expected_contacts):
    if not model or model["native_pin_nets"] != {ref: pins for ref, (_, pins) in reference.items()}:
        raise ValueError("Native behavioral pins differ from the independent OrCAD export.")
    if sum(len(pins) for _, pins in reference.values()) != expected_contacts:
        raise ValueError("Unexpected behavioral fixture contact count.")
    roles = {"in": "input", "out": "output", "0": "return"}
    for ref, net in FIXTURE_TESTPOINTS.items():
        if reference[ref] != (net, {"1": net}) or model["native_ports"].get(net) != {
            "reference": ref, "pin": "1", "role": roles[net],
        }:
            raise ValueError(f"Behavioral port {ref} differs from the independent OrCAD export.")
    wanted = {ref.lower(): pins for ref, (_, pins) in reference.items() if ref not in FIXTURE_TESTPOINTS}
    actual = {}
    for line in model["translated_netlist"].splitlines()[1:-1]:
        ref, positive, negative, _ = line.split()
        if ref in actual:
            raise ValueError(f"Duplicate behavioral projection for {ref}.")
        actual[ref] = {"1": positive, "2": negative}
    if actual != wanted:
        raise ValueError("Translated behavioral pin groups differ from the independent OrCAD export.")


def audit(path):
    data = path.read_bytes()
    xml = export_xml(data)
    mode = DYNAMICS.get(path.stem)
    reference = export_orcad(data, timer_pair=path.stem == "two_timer", behavioral=mode is not None)
    if mode:
        reader, contacts = mode
        compare_behavioral(reader(xml), reference, contacts)
        return f"all {contacts} behavioral native contacts, three ports and projected pins matched OrCAD"
    pdf = path.with_suffix(".pdf")
    if path.stem.startswith("rc_ladder_"):
        _, contacts = reference["RV1"]
        if path.stem.endswith("_pot_open"):
            if not contacts["2"].startswith(("?", "unconnected-")):
                raise ValueError("Expected OrCAD to report the unconnected wiper.")
            require_rejection("unconnected KiCad net", read_kicad, xml)
            return "unconnected wiper rejected"
        if path.stem.endswith("_pot_divider"):
            if len(set(contacts.values())) != 3:
                raise ValueError("Expected three distinct potentiometer nets.")
            require_rejection("strapped to exactly one end", read_kicad, xml)
            return "three-terminal divider rejected"
        graph = read_kicad(xml)
        compare(graph, reference, native=True)
        if analyze_graph(graph, sha256(data).hexdigest())["control"] != "VR1":
            raise ValueError("Native rheostat control was lost.")
        return "all eleven contacts and explicit wiper strap matched OrCAD"
    if path.stem == "series_rlc_joined":
        if reference["L1"][1] != {"1": "/OUT", "2": "/OUT"}:
            raise ValueError("Expected both inductor pins on OUT.")
        reason = "L1 has both ends on one node"
        require_rejection(reason, read_kicad, xml)
        require_rejection(reason, pdf_circuit_graph, pdf)
        return "joined L1 rejected by XML and PDF readers"

    if path.stem == "two_timer":
        model = timer_pair_kicad_artifacts(xml)
        if not model or model["native_pin_nets"] != {r: p for r, (_, p) in reference.items()}:
            raise ValueError("Native timer pin evidence differs from the OrCAD export.")
        wanted, actual = defaultdict(set), defaultdict(set)
        for ref, (_, contacts) in reference.items():
            for num, net in contacts.items():
                wanted[net].add((ref, num))
        for line in model["translated_netlist"].splitlines()[1:-1]:
            net_ref, *nodes, literal = line.split()
            ref = net_ref.removeprefix("X")
            value, pins = reference[ref]
            expected = {"IdealAstable": "c2d_astable", "IdealOneShot": "c2d_oneshot"}.get(value, value)
            if len(nodes) != len(pins) or literal != expected:
                raise ValueError(f"Translated timer value or pin count differs on {ref}.")
            for num, node in enumerate(nodes, 1):
                actual[node].add((ref, str(num)))
        def groups(nets):
            ports = {"gnd": "0", "0": "0", "out": "out"}
            return {(ports.get(name.removeprefix("/").lower()), frozenset(contacts))
                    for name, contacts in nets.items()}
        if groups(wanted) != groups(actual):
            raise ValueError("Translated timer pin groups/ports differ from OrCAD.")
        return "all 24 native timer contacts and seven translated nets matched OrCAD"

    if path.stem == "diode_drive":
        model = drive_kicad_artifacts(xml)
        if not model or model["native_pin_nets"] != {ref:pins for ref,(_,pins) in reference.items()}:
            raise ValueError("Native drive pin evidence differs from the OrCAD export.")
        # Evaluate all grouped terminals in actual translated SPICE order.
        graph = parse_netlist("\n".join(line for line in model["translated_netlist"].splitlines()[1:]
                                          if not line.startswith(".model ")))
        compare(graph, reference)
        return "all native drive terminals and SPICE polarities matched OrCAD"
    graph = read_kicad(xml)
    compare(graph, reference, native=True)
    if path.stem == "sallen_key_swapped":
        pins = reference["O1"][1]
        if pins["1"] != "/OUT" or pins["3"] != "/OUT" or pins["2"] == "/OUT":
            raise ValueError("Expected feedback to O1 pin 3 instead of pin 2.")
        require_rejection("negative feedback", analyze_graph, graph, sha256(data).hexdigest())
        require_rejection("OUT feedback to the inverting input", pdf_circuit_graph, pdf)
        return "XML pins matched, reversed feedback rejected by model and PDF reader"

    if path.stem in {"diode_clipper", "diode_ac_coupled"} and not pdf.exists():
        return "XML matched (no paired PDF)"
    compare(pdf_circuit_graph(pdf), reference)
    return "XML and PDF matched"


if __name__ == "__main__":
    paths = sorted((ROOT / "fixtures/kicad").glob("*.kicad_sch"))
    if not paths:
        sys.exit("No KiCad fixtures found.")
    for path in paths:
        try:
            print(path.name, audit(path))
        except (ValueError, OSError, subprocess.SubprocessError) as exc:
            sys.exit(f"{path.name} failed: {exc}")
