"""Generate an auditable circuit and publish only measured Vult exports."""

import json
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

from circuit2dsp.circuit_graph import parse_text_netlist, to_netlist
from circuit2dsp.converter import analyze_graph, read_pdf_circuit
from circuit2vult.validate import UnverifiedBlock, check_netlist, compare_filter


def read_graph(path, data):
    if path.suffix.lower() == ".pdf":
        graph, statements, _ = read_pdf_circuit(BytesIO(data))
        check_netlist(statements)
        return graph
    text = data.decode("utf-8-sig")
    check_netlist(text)
    return parse_text_netlist(text)


def convert(path: Path, destination: Path):
    """Keep the measured source, normalized deck and extraction evidence together."""
    if destination.exists() and (not destination.is_dir() or any(destination.iterdir())):
        raise ValueError("Choose a new or empty output directory.")
    data = path.read_bytes()
    digest = sha256(data).hexdigest()
    graph = read_graph(path, data)
    deck = to_netlist(graph)
    source = analyze_graph(graph, digest)["source"]
    result = compare_filter(path.stem, deck, source)
    report = {
        "status": "passed" if result.passou else "failed",
        "input_sha256": digest,
        "graph": graph,
        "analysis": result.teste,
        "measurement": result.detalhes,
        "hardware": "not_run",
    }
    if not result.passou:
        return report

    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as staging:
        folder = Path(staging)
        (folder / "circuit.cir").write_bytes(deck.encode())
        (folder / "Circuit.vult").write_bytes(source.encode())
        (folder / "report.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
        folder.rename(destination)
    return report


def run(path, destination):
    try:
        report = convert(path, destination)
    except (ValueError, OSError, UnverifiedBlock) as exc:
        print(json.dumps({"status": "unverified", "reason": str(exc)}))
        return 1
    if report["status"] != "passed":
        print(json.dumps(report, allow_nan=False))
        return 1
    print(json.dumps({"status": "passed", "analysis": report["analysis"], "output": str(destination)}))
    return 0
