"""Author-documented ten-cell MX wire expansion, conditional ideal DC only."""
import argparse
import itertools
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.check_bmc049_intake import HASHES, pinned
from scripts.check_bmc049_cell_dc import reference as cell_reference
from scripts.check_super_vcas_slider_cv import segment
from scripts import check_len_lfo_analog_threshold as worker

PRIOR = "c4312ff3ce0eff3813bb0ccab958065881dfcc2a4bcbe0104517139c2e7391fa"
FRACTIONS = ((0.,) * 10, (1.,) * 10, (.5,) * 10, (0., .25, .5, .75, 1.) * 2)
INPUTS = (*tuple(tuple(1. if i == j else 0. for i in range(10)) for j in range(10)),
          (1., 0., 0., 0., 0., -1., 0., 0., 0., 0.),
          (1., -1., .5, -.5, .2, -.2, .1, -.1, .3, -.3),
          (0.,) * 10, (5.,) * 10)
SOURCE_R = (0., 1000.)
LOADS = (10000., 100000.)
PROBES = tuple(f"cell{i}" for i in range(10)) + ("sum", "out", "i(vmx)")
A = 1e6
V_LIMIT = 1e-4
I_LIMIT = 1e-9


def deck(f, rs, load, x, *, mutant=None):
    lines = ["Conditional BMC049 rev2 two-board expansion"]
    for i, (p, v) in enumerate(zip(f, x)):
        lines += [f"Vstim{i} stim{i} 0 {v:.17g}",
                  segment(f"source{i}", f"stim{i}", f"terminal{i}", rs),
                  segment(f"top{i}", f"terminal{i}", f"wiper{i}", 100000 * (1-p)),
                  segment(f"bottom{i}", f"wiper{i}", "0", 100000 * p),
                  f"Rin{i} terminal{i} minus{i} 200k", f"Rfb{i} cell{i} minus{i} 200k",
                  f"Ecell{i} cell{i} 0 wiper{i} minus{i} {A:.17g}"]
        if not (mutant == "missing_donor5_feed" and i == 9):
            lines.append(f"Rfeed{i} cell{i} {'receiver' if i < 5 else 'donor'} 100k")
    # Dedicated zero-volt bus wire; the open mutant measures a zero-current
    # dummy branch instead of joining the boards.
    if mutant == "open_mx":
        lines += ["Vmx dummy 0 0", "Rdummy dummy 0 1k"]
    else:
        lines += ["Vmx donor receiver 0"]
    lines += ["Rsumfb sum receiver 100k", f"Esum sum 0 0 receiver {A:.17g}",
              "Rseries sum out 1k", f"Rload out 0 {load:.17g}"]
    if mutant == "second_feedback":
        lines += ["Rsecondfb second receiver 100k", f"Esecond second 0 0 receiver {A:.17g}"]
    return lines + [".op", ".end"]


def reference(f, rs, load, x):
    cells = [cell_reference(p, rs, v)[2] for p, v in zip(f, x)]
    summed = -sum(cells)
    return cells + [summed, summed * load / (1000 + load), sum(cells[5:]) / 100000]


def run(lines):
    p = subprocess.run([sys.executable, "-m", "scripts.check_bmc049_mx_expansion", "--worker"],
                       input=json.dumps(lines), text=True, capture_output=True,
                       cwd=ROOT, check=True, timeout=30)
    return json.loads(p.stdout)["values"]


def measure(directory):
    sources = pinned(directory)
    if sha256(sources["documentation.pdf"]).hexdigest() != HASHES["documentation.pdf"]:
        raise ValueError("Original PDF differs")
    raw = (ROOT / "database/source-revision-audits/bmc049-mixer-dc-691.json").read_bytes()
    if sha256(raw).hexdigest() != PRIOR:
        raise ValueError("Single-board receipt differs")
    text = subprocess.check_output(["pdftotext", "-f", "4", "-l", "5", "-layout",
                                    str(directory / "documentation.pdf"), "-"], text=True, timeout=30)
    flat = " ".join(text.split())
    for phrase in ("two PCB, 10 channel mixer", "connect the “MX” wirepads between the two PCBs",
                   "do not install the components in the section marked “mix section” on one PCB",
                   "use the “OUT” wirepad"):
        if phrase not in flat:
            raise ValueError("Original expansion wiring differs")
    rows = []
    for f, rs, load, x in itertools.product(FRACTIONS, SOURCE_R, LOADS, INPUTS):
        wanted = reference(f, rs, load, x)
        actual = run(deck(f, rs, load, x))
        err_v = max(abs(a-b) for a,b in zip(actual[:-1], wanted[:-1]))
        err_i = abs(actual[-1] - wanted[-1])
        guard = max(abs(v) for v in wanted[:-1]) < 10
        rows.append({"fractions": f, "source_resistance_ohm": rs, "load_ohm": load,
                     "inputs": x, "expected": wanted, "actual": actual,
                     "max_error_v": err_v, "mx_current_error_a": err_i,
                     "numeric_pass": err_v <= V_LIMIT and err_i <= I_LIMIT,
                     "within_10v_hypothetical_guard": guard})
    mutants = {}
    f = (1.,) * 10
    x = (0.,) * 9 + (1.,)
    wanted = reference(f, 1000., 100000., x)
    for mutant in ("open_mx", "missing_donor5_feed", "second_feedback"):
        actual = run(deck(f, 1000., 100000., x, mutant=mutant))
        err = abs(actual[-2] - wanted[-2])
        if err <= V_LIMIT:
            raise ValueError(f"{mutant} escaped")
        mutants[mutant] = err
    return {"scope": "BMC049_rev2_documented_conditional_ideal_MX_expansion",
            "source_sha256": HASHES, "single_board_receipt_sha256": PRIOR,
            "wiring_page": 4, "cell_count": 10, "receiver_mixer_count": 1,
            "donor_fifth_cell_uses_TL072_half": [6, 5, 7],
            "out_to_out_connection": False, "probes": PROBES,
            "voltage_limit_v": V_LIMIT, "mx_current_limit_a": I_LIMIT,
            "rows": rows, "numeric_passes": sum(r["numeric_pass"] for r in rows),
            "accepted": sum(r["numeric_pass"] and r["within_10v_hypothetical_guard"] for r in rows),
            "mutant_output_errors_v": mutants, "actual_board_population_qualified": False,
            "physical_mx_and_knob_qualified": False, "whole_circuit_DSP_qualified": False,
            "physical_fidelity": "not_run"}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--worker", action="store_true")
    p.add_argument("--directory", type=Path)
    a = p.parse_args()
    if a.worker:
        worker.PROBES = PROBES
        print(json.dumps(worker.worker(json.load(sys.stdin)), allow_nan=False))
    else:
        if a.directory is None:
            p.error("--directory is required")
        print(json.dumps(measure(a.directory), sort_keys=True, separators=(",", ":"), allow_nan=False))
