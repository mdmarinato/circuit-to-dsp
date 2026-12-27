"""Numerically check a loaded authored inverting amplifier on the finite CLI."""
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np

from scripts.report_rc_fidelity import errors, impulse
from scripts.spice_decks import ac_responses

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "fixtures/owned-opamp/loaded-inverting.cir"
FS = 48000
# Independent native SPICE realization: fixed VCVS/RC plus ideal buffer
# isolates the pole while the external RC remains explicitly after feedback.
NATIVE = """.netlist
Rinput in summing 10000
Rfeedback vbuf summing 22000
Eerr raw 0 0 summing 80000
Rpole raw dominant 1000
Cpole dominant 0 45.47284088339867u
Ebuffer vbuf 0 dominant 0 1
Risolate vbuf out 1000
Rparallel out 0 68000
Cparallel out 0 22n
.end
"""


def analytic(f):
    a = 80000 / (1 + 1j * f / 3.5)
    load = 1 / (1 / 68000 + 2j * np.pi * f * 22e-9)
    divider = load / (1000 + load)
    return -2.2 * a / (a + 3.2) * divider, -2.2 * divider


def check():
    with TemporaryDirectory(prefix="owned-opamp-invert-") as tmp:
        out = Path(tmp) / "bundle"
        env = dict(os.environ, PATH=str(ROOT / "node_modules/.bin") + os.pathsep + os.environ.get("PATH", ""))
        run = subprocess.run([sys.executable, "-m", "circuit2vult.circuit2vult", str(FIXTURE),
                              "--opamp", "80000", "280000", "--out", str(out)],
                             cwd=ROOT, env=env, check=True, capture_output=True, timeout=90)
        receipt = json.loads(run.stdout)
        if receipt["status"] != "passed":
            raise ValueError(f"Finite CLI did not validate: {receipt}")
        values, digest = impulse((out / "Circuit.vult").read_text())
    hz = np.geomspace(20, 20000, 64)
    mapped = FS / np.pi * np.tan(np.pi * hz / FS)
    spice = np.array(ac_responses({"independent": NATIVE}, mapped)["independent"])
    formula, ideal = analytic(mapped)
    response = np.exp(-2j * np.pi * hz[:, None] * (np.arange(len(values)) / FS)) @ values
    comparisons = errors(response, spice), errors(formula, spice), errors(ideal, spice)
    for agreement in comparisons[:2]:
        if not agreement["max_gain_db"] < .001 or not agreement["max_phase_deg"] < .01:
            raise ValueError(f"Nominal tolerance missed: {agreement}")
    if comparisons[2]["max_phase_deg"] <= 5:
        raise ValueError("Ideal approximation did not separate from finite model.")
    dc = float(sum(values))
    if not -2.2 < dc < -2.1:
        raise ValueError("Expected a negative loaded DC gain.")
    return {"scope": "owned_loaded_finite_inverting_amplifier_numeric_only",
            "cli_status": receipt["status"], "kernel_sha256": digest, "sample_rate_hz": FS,
            "bilinear_mapped_points": len(hz), "loaded_dc_gain": dc,
            "compiled_vs_ngspice": comparisons[0], "analytic_vs_ngspice": comparisons[1],
            "ideal_vs_ngspice": comparisons[2], "hardware": "not_run"}


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
