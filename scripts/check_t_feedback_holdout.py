"""Independent numerical oracle for the frozen authored T-feedback topology."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from circuit2dsp.opamp import DominantPole
from circuit2vult.automatic import convert
from scripts.report_rc_fidelity import errors, impulse
from scripts.spice_decks import ac_responses

INPUT_SHA256 = "b4e1ea77d5b6b1acf1bfc2d0bd389bd22bfe0bbc768e2e952ba490f9c44a08bf"
FS, A0, GBW = 48000, 80000, 280000
GAIN_LIMIT_DB, PHASE_LIMIT_DEG = .001, .01
# Independent literal decks: node labels and components do not come from
# the native parser, generated model or product comparison deck.
PASSIVES = """Rinput in summing 10000
Rinner midpoint summing 4700
Router out midpoint 4700
Rshunt midpoint 0 10000
Rexternal out 0 68000
"""
FINITE = """Eerr raw 0 0 summing 80000
Rpole raw pole 1000
Cpole pole 0 45.47284088339867u
Ebuffer out 0 pole 0 1
"""
# A separate high-gain zero-pole SPICE surrogate for the ideal comparator.
IDEAL = "Eideal out 0 0 summing 1e9\n"


def frequency_grid():
    hz = np.geomspace(20, 20000, 64)
    return hz, FS / np.pi * np.tan(np.pi * hz / FS)


def analytic(f, finite):
    # KCL at the summing and tee nodes gives
    # Out = D*Vminus - N*Vin where Vminus = -Out/A(s).
    k = 1 + 4700 / 4700 + 4700 / 10000
    n = k * 4700 / 10000
    d = k * (1 + 4700 / 10000) - 4700 / 4700
    if not finite:
        return np.full(np.shape(f), -n, dtype=complex)
    a = A0 / (1 + 1j * np.asanyarray(f) / (GBW / A0))
    return -n * a / (a + d)


def measure_reference():
    _, mapped = frequency_grid()
    def deck(parts, amp):
        return ".netlist\n" + parts + amp + ".end\n"

    # A wrong junction attachment, not an alternative valid family.
    wrong = PASSIVES.replace("Rshunt midpoint 0", "Rshunt summing 0")
    modes = ac_responses({"ideal": deck(PASSIVES, IDEAL), "finite": deck(PASSIVES, FINITE),
                           "wrong": deck(wrong, FINITE)}, mapped)
    return {key: np.asarray(values) for key, values in modes.items()}


def agree(observed, reference):
    if not np.all(np.isfinite(observed)) or not np.all(np.isfinite(reference)):
        raise ValueError("Nonfinite response cannot pass the holdout.")
    result = errors(observed, reference)
    if not (result["max_gain_db"] <= GAIN_LIMIT_DB and
            result["max_phase_deg"] <= PHASE_LIMIT_DEG):
        raise ValueError(f"Frozen tolerance missed: {result}")
    return result


def oracle():
    hz, mapped = frequency_grid()
    modes = measure_reference()
    checks = {key: agree(analytic(mapped, key == "finite"), modes[key])
              for key in ("ideal", "finite")}
    mutant = errors(modes["wrong"], modes["finite"])
    if mutant["max_gain_db"] <= GAIN_LIMIT_DB and mutant["max_phase_deg"] <= PHASE_LIMIT_DEG:
        raise ValueError("Wrong tee shunt unexpectedly passed.")
    return hz, modes, {"math_vs_ngspice": checks, "misplaced_shunt_vs_nominal": mutant}


def replay(input_path):
    raw = input_path.read_bytes()
    if sha256(raw).hexdigest() != INPUT_SHA256:
        raise ValueError("Input SHA-256 is not the frozen authored fixture.")
    hz, modes, report = oracle()
    with TemporaryDirectory(prefix="owned-t-feedback-") as tmp:
        root = Path(tmp)
        source = root / "source.cir"
        source.write_bytes(raw)
        for mode in ("ideal", "finite"):
            bundle = root / mode
            receipt = convert(source, bundle, opamp=DominantPole(A0, GBW) if mode == "finite" else None)
            if receipt.get("status") != "passed" or receipt.get("input_sha256") != INPUT_SHA256:
                raise ValueError(f"{mode} conversion lacks a matching passing receipt.")
            values, kernel_sha = impulse((bundle / "Circuit.vult").read_text())
            response = np.exp(-2j * np.pi * hz[:, None] * (np.arange(len(values)) / FS)) @ values
            if not -1.162 < float(sum(values)) < -1.160:
                raise ValueError(f"{mode} has the wrong negative DC gain.")
            report[mode] = {"kernel_sha256": kernel_sha, "vs_ngspice": agree(response, modes[mode])}
    return {"scope": "authored_t_feedback_numeric_only", "hardware": "not_run",
            "input_sha256": INPUT_SHA256, "sample_rate_hz": FS,
            "bilinear_mapped_points": len(hz), **report}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, nargs="?", help="exact frozen T-feedback fixture")
    args = parser.parse_args()
    result = replay(args.source) if args.source else oracle()[2]
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
