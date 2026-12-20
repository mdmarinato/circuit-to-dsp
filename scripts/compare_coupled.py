"""Check each voltage of a fixed R/C diode network against ngspice offline."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from circuit2dsp.circuit_graph import parse_text_netlist, to_netlist
from circuit2dsp.coupled import CoupledSolver, ConvergenceError
from circuit2vult.validate import (DIODE_DC_LIMIT, TRANSIENT_LIMITS, check_netlist,
                                   diode_stimuli, transient_metrics)
from scripts.spice_decks import diode_probes


def render(solver, samples):
    traces = {node: np.empty(len(samples)) for node in solver.nodes}
    worst = 0
    for i, sample in enumerate(samples):
        try:
            values, updates = solver.step(float(sample))
        except ConvergenceError as exc:
            raise ConvergenceError(f"Sample {i}: {exc}") from exc
        worst = max(worst, updates)
        for node, voltage in values.items():
            traces[node][i] = voltage
    return traces, worst


def compare(raw):
    text = raw.decode("utf-8")
    check_netlist(text)
    graph = parse_text_netlist(text)
    deck = to_netlist(graph)
    dc = CoupledSolver(graph, None)
    # Keep the DC sweep independent of the two zero-state transients.
    _, expected, _ = diode_probes(deck, [0., 0.], 48000, dc.nodes)
    measured, worst = render(dc, np.linspace(-1, 1, 201))
    errors = {node: float(np.max(abs(measured[node] - expected[node]))) for node in dc.nodes}
    report = {
        "input_sha256": sha256(raw).hexdigest(), "netlist": deck, "graph": graph,
        "solver": "coupled_newton", "reference": "ngspice", "temperature_c": 27,
        "active_nodes": dc.active, "eliminated_nodes": dc.interior,
        "ports": [{"nodes": pair, "diodes": ids} for pair, ids in dc.ports.items()],
        "dc": {"peak_error_v": errors, "limit_v": DIODE_DC_LIMIT, "max_updates": worst,
               "points": 201, "range_v": [-1, 1], "passed": max(errors.values()) <= DIODE_DC_LIMIT},
        "sample_rate_hz": 48000, "limits": TRANSIENT_LIMITS, "runs": [],
        "hardware": "unverified", "vult": "not tested",
    }
    for name, stimulus in diode_stimuli().items():
        _, _, target = diode_probes(deck, stimulus, 48000, dc.nodes, sweep=False)
        for factor in (1, 2, 4):
            solver = CoupledSolver(graph, 48000 * factor)
            samples = np.interp(np.arange((len(stimulus) - 1) * factor + 1) / factor,
                                np.arange(len(stimulus)), stimulus)
            traces, worst = render(solver, samples)
            probes = {node: transient_metrics(target[node], traces[node][::factor], stimulus)
                      for node in dc.nodes}
            report["runs"].append({
                "stimulus": name, "internal_rate_hz": 48000 * factor,
                "max_updates": worst, "probes": probes,
                "passed": all(r["passed"] for r in probes.values()),
            })
    report["passed"] = report["dc"]["passed"] and all(r["passed"] for r in report["runs"])
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--out", type=Path, required=True, help="New JSON report path.")
    args = parser.parse_args()
    try:
        result = compare(args.input.read_bytes())
        text = json.dumps(result, indent=2, allow_nan=False)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open("x", encoding="utf-8") as output:
            output.write(text + "\n")
    except (ValueError, OSError, RuntimeError) as exc:
        parser.error(str(exc))
    print(f"{'Passed' if result['passed'] else 'Failed'} · diode ports {len(result['ports'])} · "
          f"{len(result['dc']['peak_error_v'])} voltage probes · {args.out}")
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
