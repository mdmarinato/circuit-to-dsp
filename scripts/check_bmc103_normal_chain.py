"""Conditional low-signal input-normal loading, with diodes forced open."""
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

PRIOR = "ed864403241e9400fd38af293d2819fd4b2754c1034f1b874cc707e659aef92f"
LEVELS = (-0.04, 0.03, -0.02, 0.01)
LOADS = (1300000., 320000., 100000., 100000.)
SOURCE_R = (1000., 10000.)
PROBES = tuple(f"in{i}" for i in range(1, 5)) + tuple(f"clip{i}" for i in range(1, 5))
LIMIT = 1e-10


def groups(mask):
    # Each unpatched contact bridges to the previous input, not to input 1.
    last = -1
    result = []
    for i, patched in enumerate(mask):
        if patched:
            last = i
        result.append(last)
    return result


def reference(mask, rs):
    inputs = []
    for group in groups(mask):
        if group < 0:
            inputs.append(0.)
        else:
            conductance = sum(1 / LOADS[i] for i, g in enumerate(groups(mask)) if g == group)
            inputs.append(LEVELS[group] / (1 + rs * conductance))
    return inputs + [inputs[0] * 12 / 13, inputs[1] * 22 / 32,
                     -inputs[2] * .22, -inputs[3] * .33]


def deck(mask, rs, *, wrong=False):
    lines = ["Original BMC103 conditional inputs with open clamp diodes"]
    nodes = []
    previous = "0"
    for i, patched in enumerate(mask, 1):
        if patched:
            node = f"group{i}"
            lines += [f"Vsrc{i} stimulus{i} 0 {LEVELS[i-1]:.17g}",
                      f"Rsource{i} stimulus{i} {node} {rs:.17g}"]
        else:
            node = nodes[0] if wrong and nodes else previous
        nodes.append(node)
        previous = node
        lines += [f"Eprobe{i} in{i} 0 {node} 0 1"]
    for i, node in enumerate(nodes, 1):
        if i <= 2:
            lines += [f"Rin{i} {node} clip{i} 100k", f"Rshunt{i} clip{i} 0 {1200000 if i == 1 else 220000}"]
        else:
            lines += [f"Vvirtual{i} virtual{i} 0 0", f"Rin{i} {node} virtual{i} 100k", f"Eclip{i} clip{i} 0 {node} 0 {-.22 if i == 3 else -.33}"]
    return lines + [".op", ".end"]


def run(lines):
    proc = subprocess.run([sys.executable, "-m", "scripts.check_bmc103_normal_chain", "--worker"],
                          input=json.dumps(lines), text=True, capture_output=True,
                          cwd=ROOT, check=True, timeout=30)
    return json.loads(proc.stdout)["values"]


def measure():
    raw = (ROOT / "database/source-revision-audits/bmc103-intake-699.json").read_bytes()
    if sha256(raw).hexdigest() != PRIOR:
        raise ValueError("Exact original source review differs")
    rows = []
    for mask, rs in itertools.product(itertools.product((False, True), repeat=4), SOURCE_R):
        expected = reference(mask, rs)
        actual = run(deck(mask, rs))
        error = max(abs(a - b) for a, b in zip(actual, expected))
        rows.append({"mask": mask, "source_resistance_ohm": rs, "expected": expected,
                     "actual": actual, "max_error_v": error, "pass": error <= LIMIT})
    mask = (True, True, False, False)
    actual = run(deck(mask, 1000, wrong=True))
    error = max(abs(a - b) for a, b in zip(actual, reference(mask, 1000)))
    if error <= LIMIT:
        raise ValueError("Always-first mutation escaped")
    return {"scope": "BMC103_conditional_open_diode_low_signal_input_loading",
            "prior_sha256": PRIOR, "probes": PROBES, "forced_source_voltages": LEVELS,
            "first_unpatched_ground_assumption": True, "diodes_forced_open": True,
            "soft_cell_virtual_ground_assumption": True, "tolerance_v": LIMIT,
            "rows": rows, "passes": sum(r["pass"] for r in rows),
            "always_first_mutant_error_v": error, "physical_jacks_qualified": False,
            "nonlinear_devices_qualified": False,
            "whole_circuit_DSP_qualified": False, "physical_fidelity": "not_run"}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--worker", action="store_true")
    if p.parse_args().worker:
        spice.PROBES = PROBES
        print(json.dumps(spice.worker(json.load(sys.stdin)), allow_nan=False))
    else:
        print(json.dumps(measure(), sort_keys=True, separators=(",", ":"), allow_nan=False))
