"""Input-driven bounded interpolation of the pinned silicon typical graph, not playback."""
import argparse
import bisect
import itertools
import json
import math
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.check_bmc103_silicon_loadline import forced_input, reference, LOADS
from scripts import check_len_lfo_analog_threshold as spice
from scripts.check_len_mixer2_detector_evidence import diode_graph

PRIOR = "51871772244bcfeba21efca380d67b747875273b5f5ad43de8e77d4395b7ad6e"
GRAPH = "addd05f9e1d5b9eaaf718f719a6a691ab4ec45350ff6e92ec6617f8948b32887"
PROBES = ("clip", "out", "i(vgraph)")
V_LIMIT = 1e-7
I_LIMIT = 1e-12
A = 1e10


def knots(cell, graph):
    return [forced_input(cell, 1, point["current_a"], point["typical_forward_v"])
            for point in graph]


def solve_bounded(cell, voltage, graph, load):
    if cell not in ("hard", "soft") or type(voltage) not in (float, int) or not math.isfinite(voltage):
        raise ValueError("Invalid silicon stimulus")
    if load not in LOADS:
        raise ValueError("Unreviewed hypothetical load")
    sign = -1 if voltage < 0 else 1
    magnitude = abs(voltage)
    grid = knots(cell, graph)
    if magnitude < grid[0]:
        return {"status": "refused_below_typical_graph", "domain_v": [grid[0], grid[-1]]}
    if magnitude > grid[-1]:
        return {"status": "refused_above_typical_graph", "domain_v": [grid[0], grid[-1]]}
    index = min(bisect.bisect_right(grid, magnitude)-1, len(grid)-2)
    lo, hi = graph[index:index+2]
    f = (magnitude-grid[index])/(grid[index+1]-grid[index])
    current = lo["current_a"] + f*(hi["current_a"]-lo["current_a"])
    forward = lo["typical_forward_v"] + f*(hi["typical_forward_v"]-lo["typical_forward_v"])
    return {"status": "interpolated_conditional", "domain_v": [grid[0], grid[-1]],
            "segment": index, "current_a": current, "forward_v": forward,
            "expected": reference(cell, sign, current, forward, load)}


def deck(cell, voltage, load, graph, index, *, mutant=None):
    lo, hi = graph[index:index+2]
    r = (hi["typical_forward_v"]-lo["typical_forward_v"])/(hi["current_a"]-lo["current_a"])
    b = lo["typical_forward_v"]-r*lo["current_a"]
    sign = -1 if voltage < 0 else 1
    if mutant == "wrong_graph_sign":
        sign = -sign
    lines = ["Bounded silicon interpolation: independent selected-segment resistor and offset",
             f"Vin input 0 {voltage:.17g}"]
    if cell == "hard":
        lines += ["Rin input clip 100k", "Rshunt clip 0 " + ("220k" if mutant == "wrong_resistor" else "1.2meg"),
                  f"Rgraph clip intermediate {r:.17g}", f"Vgraph intermediate 0 {sign*b:.17g}",
                  "Eout makeup 0 clip 0 13"]
    else:
        lines += ["Rin input minus 100k", "Rfb clip minus " + ("33k" if mutant == "wrong_resistor" else "22k"),
                  f"Rgraph minus intermediate {r:.17g}", f"Vgraph intermediate clip {sign*b:.17g}",
                  f"Eclip clip 0 0 minus {A:.17g}", "Eout makeup 0 clip 0 -12"]
    return lines + ["Rseries makeup out 1k", f"Rload out 0 {load:.17g}", ".op", ".end"]


def run(lines):
    proc = subprocess.run([sys.executable, "-m", "scripts.check_bmc103_bounded_inverse", "--worker"],
                          input=json.dumps(lines), text=True, capture_output=True,
                          cwd=ROOT, check=True, timeout=30)
    return json.loads(proc.stdout)["values"]


def stimuli(cell, graph):
    grid = knots(cell, graph)
    # Independent signed input volts plus midpoints between every pinned knot.
    values = {0., .1, 1., 5., 12., 13., grid[0], grid[-1],
              grid[0]-1e-6, grid[-1]+1e-6}
    values.update((a+b)/2 for a,b in zip(grid[:-1], grid[1:]))
    return sorted(values | {-v for v in values})


def measure(diode):
    for name, digest in (("bmc103-silicon-loadline-701.json", PRIOR), ("len-mixer2-detector-evidence-261.json", GRAPH)):
        if sha256((ROOT / "database/source-revision-audits" / name).read_bytes()).hexdigest() != digest:
            raise ValueError("Prior exact evidence differs")
    graph = diode_graph(diode)
    prior = json.loads((ROOT / "database/source-revision-audits/len-mixer2-detector-evidence-261.json").read_bytes())
    if graph != prior["diode_family_typical_low_current_graph"]:
        raise ValueError("Graph readings differ")
    rows = []
    for cell, load in itertools.product(("hard", "soft"), LOADS):
        for voltage in stimuli(cell, graph):
            result = solve_bounded(cell, voltage, graph, load)
            row = {"cell": cell, "stimulus_v": voltage, "load_ohm": load, **result}
            if result["status"] == "interpolated_conditional":
                actual = run(deck(cell, voltage, load, graph, result["segment"]))
                target = result["expected"]
                err_v = max(abs(a-b) for a,b in zip(actual[:2], target[:2]))
                err_i = abs(actual[2]-target[2])
                lo,hi = graph[result["segment"]:result["segment"]+2]
                inside = lo["current_a"]-I_LIMIT <= abs(actual[2]) <= hi["current_a"]+I_LIMIT
                row.update(actual=actual, max_error_v=err_v, current_error_a=err_i,
                           within_selected_current_segment=inside,
                           numeric_pass=inside and err_v<=V_LIMIT and err_i<=I_LIMIT)
            rows.append(row)
    mutants = {}
    for cell, mutant in itertools.product(("hard", "soft"), ("wrong_resistor", "wrong_graph_sign")):
        wanted = solve_bounded(cell, 5., graph, 100000.)
        actual = run(deck(cell, 5., 100000., graph, wanted["segment"], mutant=mutant))
        err = max(abs(a-b) for a,b in zip(actual[:2], wanted["expected"][:2]))
        if err <= V_LIMIT:
            raise ValueError(f"{cell}/{mutant} escaped")
        mutants[f"{cell}_{mutant}"] = err
    accepted = [r for r in rows if r["status"] == "interpolated_conditional"]
    return {"scope": "BMC103_input_driven_bounded_family_typical_graph_interpolation",
            "prior_receipt_sha256": PRIOR, "graph_receipt_sha256": GRAPH,
            "temperature_c": 25, "external_source_resistance_ohm": 0,
            "soft_hypothetical_amplifier_gain": A,
            "voltage_limit_v": V_LIMIT, "current_limit_a": I_LIMIT,
            "endpoint_policy": "closed nominal domain, no extrapolation",
            "rows": rows, "interpolated": len(accepted),
            "numeric_passes": sum(r["numeric_pass"] for r in accepted),
            "below_domain_refused": sum(r["status"] == "refused_below_typical_graph" for r in rows),
            "above_domain_refused": sum(r["status"] == "refused_above_typical_graph" for r in rows),
            "mutant_voltage_errors_v": mutants,
            "full_waveform_cross_zero_qualified": False,
            "actual_diode_model_qualified": False, "LED_qualified": False,
            "whole_circuit_DSP_qualified": False, "physical_fidelity": "not_run"}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--worker", action="store_true")
    p.add_argument("--diode", type=Path)
    a = p.parse_args()
    if a.worker:
        spice.PROBES = PROBES
        print(json.dumps(spice.worker(json.load(sys.stdin)), allow_nan=False))
    else:
        if a.diode is None:
            p.error("--diode required")
        print(json.dumps(measure(a.diode), sort_keys=True, separators=(",", ":"), allow_nan=False))
