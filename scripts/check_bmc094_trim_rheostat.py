"""Conditional source-loaded original BMC094 trim rheostat DC before coupling."""
import argparse
import itertools
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.check_super_vcas_slider_cv import segment
from scripts import check_len_lfo_analog_threshold as worker

PRIOR = "274b04a208af613c4160011bdcf5f273aa9b77c26db8c410c36a8467846b6088"
TRIMS = (50000., 10000.)
FRACTIONS = (0., .1, .25, .5, .75, 1.)
SOURCE_R = (0., 1000., 10000.)
LEVELS = (-5., 1., 5.)
PROBES = ("terminal", "trim", "buffer", "inv", "i(vstim)")
A = 1e6
V_LIMIT = 1e-5
I_LIMIT = 1e-10


def reference(trim, f, rs, v):
    r = trim*f
    cur = v/(rs+68000+r)
    return [v-cur*rs, cur*r, cur*r, -cur*r, -cur]


def deck(trim, f, rs, v, *, mutant=False):
    lines = ["Original BMC094 conditional trim rheostat before output coupling",
             f"Vstim stim 0 {v:.17g}", segment("source", "stim", "terminal", rs)]
    if mutant:
        lines += ["Rinput terminal top 68k",
                  segment("upper", "top", "trim", trim*(1-f)),
                  segment("lower", "trim", "0", trim*f)]
    else:
        lines += ["Rinput terminal trim 68k", segment("rheo", "trim", "0", trim*f)]
    lines += [f"Ebuf buffer 0 trim buffer {A:.17g}", "Rin buffer minus 10k",
              "Rfb inv minus 10k", f"Einv inv 0 0 minus {A:.17g}"]
    return lines + [".op", ".end"]


def run(lines):
    proc = subprocess.run([sys.executable, "-m", "scripts.check_bmc094_trim_rheostat", "--worker"],
                          input=json.dumps(lines), text=True, capture_output=True,
                          cwd=ROOT, check=True, timeout=30)
    return json.loads(proc.stdout)["values"]


def measure():
    raw = (ROOT / "database/source-revision-audits/bmc094-intake-709.json").read_bytes()
    if sha256(raw).hexdigest() != PRIOR:
        raise ValueError("Original source receipt differs")
    rows = []
    for trim, f, rs, v in itertools.product(TRIMS, FRACTIONS, SOURCE_R, LEVELS):
        wanted = reference(trim, f, rs, v)
        actual = run(deck(trim, f, rs, v))
        err_v = max(abs(a-b) for a,b in zip(actual[:4], wanted[:4]))
        err_i = abs(actual[-1]-wanted[-1])
        rows.append({"trim_total_ohm": trim, "electrical_fraction": f,
                     "source_resistance_ohm": rs, "input_v": v,
                     "expected": wanted, "actual": actual, "max_error_v": err_v,
                     "current_error_a": err_i, "pass": err_v <= V_LIMIT and err_i <= I_LIMIT})
    wanted = reference(50000., .5, 1000., 5.)
    actual = run(deck(50000., .5, 1000., 5., mutant=True))
    negative = abs(actual[1]-wanted[1])
    if negative <= V_LIMIT:
        raise ValueError("Incorrect three-terminal pot escaped")
    return {"scope": "BMC094_conditional_nominal_rheostat_and_ideal_amplifiers_before_coupling",
            "prior_receipt_sha256": PRIOR, "probes": PROBES, "hypothetical_gain": A,
            "voltage_limit_v": V_LIMIT, "current_limit_a": I_LIMIT,
            "rows": rows, "passes": sum(r["pass"] for r in rows),
            "wrong_three_terminal_pot_error_v": negative,
            "fitted_trim_and_calibration_qualified": False, "actual_TL084_qualified": False,
            "external_AC_coupled_output_qualified": False, "whole_circuit_DSP_qualified": False,
            "physical_fidelity": "not_run"}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--worker", action="store_true")
    if p.parse_args().worker:
        worker.PROBES = PROBES
        print(json.dumps(worker.worker(json.load(sys.stdin)), allow_nan=False))
    else:
        print(json.dumps(measure(), sort_keys=True, separators=(",", ":"), allow_nan=False))
