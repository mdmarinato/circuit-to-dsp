"""Forced silicon-clamp load-line check from a family-typical manufacturer graph."""
import argparse
import itertools
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import check_len_lfo_analog_threshold as spice
from scripts.check_len_mixer2_detector_evidence import DIODE_SHA, diode_graph

INTAKE = "ed864403241e9400fd38af293d2819fd4b2754c1034f1b874cc707e659aef92f"
GRAPH = "addd05f9e1d5b9eaaf718f719a6a691ab4ec45350ff6e92ec6617f8948b32887"
PROBES = ("clip", "out", "i(vsense)")
LOADS = (10000., 100000.)
LIMIT = 1e-10


def forced_input(cell, sign, current, vf):
    return sign * (vf + 100000 * (current + vf / 1200000) if cell == "hard"
                   else 100000 * (current + vf / 22000))


def reference(cell, sign, current, vf, load):
    clip = sign * vf if cell == "hard" else -sign * vf
    output = (13 * clip if cell == "hard" else -12 * clip) * load / (1000 + load)
    return [clip, output, sign * current]


def deck(cell, sign, current, vf, load, *, wrong=False):
    vin = forced_input(cell, sign, current, vf)
    clip = sign * vf if cell == "hard" else -sign * vf
    lines = ["Independent conditional graph-point load line", f"Vin input 0 {vin:.17g}"]
    if cell == "hard":
        lines += ["Rin input clip 100k", "Rshunt clip 0 " + ("220k" if wrong else "1.2meg"),
                  f"Vsense clip 0 {clip:.17g}", "Eout makeup 0 clip 0 13"]
    else:
        lines += ["Rin input minus 100k", "Rfb clip minus " + ("33k" if wrong else "22k"),
                  "Vsense minus 0 0", f"Vforce clip 0 {clip:.17g}", "Eout makeup 0 clip 0 -12"]
    return lines + ["Rseries makeup out 1k", f"Rload out 0 {load:.17g}", ".op", ".end"]


def run(lines):
    proc = subprocess.run([sys.executable, "-m", "scripts.check_bmc103_silicon_loadline", "--worker"],
                          input=json.dumps(lines), text=True, capture_output=True,
                          cwd=ROOT, check=True, timeout=30)
    return json.loads(proc.stdout)["values"]


def measure(diode):
    for path, digest in [("bmc103-intake-699.json", INTAKE), ("len-mixer2-detector-evidence-261.json", GRAPH)]:
        if sha256((ROOT / "database/source-revision-audits" / path).read_bytes()).hexdigest() != digest:
            raise ValueError("Prior source receipt differs")
    graph = diode_graph(diode)
    prior = json.loads((ROOT / "database/source-revision-audits/len-mixer2-detector-evidence-261.json").read_bytes())
    if graph != prior["diode_family_typical_low_current_graph"]:
        raise ValueError("Graph readings differ")
    rows = []
    for cell, sign, load, g in itertools.product(("hard", "soft"), (-1, 1), LOADS, graph):
        i, vf = g["current_a"], g["typical_forward_v"]
        target = reference(cell, sign, i, vf, load)
        actual = run(deck(cell, sign, i, vf, load))
        errors = [abs(a - b) for a, b in zip(actual, target)]
        rows.append({"cell": cell, "sign": sign, "load_ohm": load, "graph": g,
                     "imposed_input_v": forced_input(cell, sign, i, vf),
                     "expected": target, "actual": actual, "max_error": max(errors),
                     "pass": max(errors) <= LIMIT})
    mutants = {}
    for cell in ("hard", "soft"):
        g = graph[4]; i, vf = g["current_a"], g["typical_forward_v"]
        error = max(abs(a - b) for a, b in zip(run(deck(cell, 1, i, vf, LOADS[0], wrong=True)),
                                               reference(cell, 1, i, vf, LOADS[0])))
        if error <= LIMIT:
            raise ValueError("Wrong clamp resistor escaped")
        mutants[cell] = error
    return {"scope": "BMC103_conditional_forced_family_typical_silicon_loadline",
            "source_sha256": DIODE_SHA, "intake_sha256": INTAKE, "graph_receipt_sha256": GRAPH,
            "typical_graph_temperature_c": 25, "current_domain_a": [graph[0]["current_a"], graph[-1]["current_a"]],
            "probes": PROBES, "tolerance": LIMIT, "rows": rows,
            "passes": sum(r["pass"] for r in rows), "wrong_resistor_errors": mutants,
            "actual_diode_manufacturer_and_model_qualified": False,
            "nonlinear_curve_or_reverse_current_qualified": False, "LED_qualified": False,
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
            p.error("--diode is required")
        print(json.dumps(measure(a.diode), sort_keys=True, separators=(",", ":"), allow_nan=False))
