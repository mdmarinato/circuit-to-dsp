"""Audit convergence at the first control-ramp wrap in the original CircuitJS VCO."""

import argparse
from hashlib import sha256
import json
import math
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from scripts.check_circuitjs_relaxation_engine import ENGINE_SHA, exact_checkout, run_engine, unique_edit

SOURCE_SHA256 = "d6ae9ef1cac15c86791b7e71d63cbb97a76a8b082da17f49d893fcf951a946e7"
SOURCE_PATH = "ts/public/circuits/vco.txt"
STEP = 1 / 64_000
STEPS = 8192
WRAP_S = .1
MARKER = "stop Convergence failed!"
SOLVERS = {"auto": "0", "dense": "1", "sparse": "2"}
BOUNDARY_FIELDS = ("status", "completed_steps", "rising_rail_crossings", "rising_crossings_after_first_wrap")



def summarize(text, expected_count, step):
    rows = text.splitlines()
    stopped = bool(rows and rows[-1] == MARKER)
    if stopped:
        rows.pop()
    if len(rows) > expected_count or (len(rows) != expected_count and not stopped):
        raise ValueError("Unexpected trace extent or termination.")
    if len(rows) == expected_count and stopped:
        raise ValueError("Stop marker contradicts a complete trace.")
    peaks, first_control, last_control = [], None, None
    last_t, previous = 0., None
    drops = []
    for i, row in enumerate(rows, 1):
        state, delim, current = row.partition("|")
        if not delim or len(state.split()) != 10 or len(current.split()) != 32:
            raise ValueError("Unexpected trace format or node count.")
        voltages, currents = list(map(float, state.split())), list(map(float, current.split()))
        if not all(map(math.isfinite, voltages + currents)):
            raise ValueError("The trace contains nonfinite signals.")
        t, ground, _, ideal_half, _, _, output, control, _, supply = voltages
        if (abs(t - i * step) > 1e-12 or abs(ground) > 1e-9 or abs(supply - 5) > 1e-9
                or not 0 <= control <= 5.000001 or abs(ideal_half - control / 2) > 1e-8
                or not -.1 <= output <= 5.15):
            raise ValueError("Clock or node electrical bounds did not match.")
        if previous is not None:
            if previous < 1 and output > 4:
                peaks.append(t)
            if last_control - control > 2.:
                drops.append(t)
        else:
            first_control = control
        last_t, last_control, previous = t, control, output
    return {
        "trace_sha256": sha256(text.encode()).hexdigest(),
        "requested_steps": expected_count, "completed_steps": len(rows),
        "status": "convergence_failed" if stopped else "complete",
        "last_time_s": last_t, "initial_control_v": first_control, "last_control_v": last_control,
        "control_wraps_s": drops, "rising_rail_crossings": len(peaks),
        "rising_crossings_after_first_wrap": sum(t > WRAP_S for t in peaks),
    }


def check_matrix(cases):
    original, half, lower, nominal_dc, high_dc = (
        cases[k] for k in ("original_ramp", "half_step_ramp", "lower_ceiling_ramp", "fixed_3v", "fixed_4p9v")
    )
    for failed in (original, lower):
        if (failed["status"] != "convergence_failed" or failed["control_wraps_s"]
                or abs(failed["last_time_s"] - WRAP_S) > 1e-12 or failed["rising_rail_crossings"] < 20):
            raise ValueError("The original-resolution wrap failure no longer reproduces.")
    if (half["status"] != "complete" or len(half["control_wraps_s"]) != 1
            or abs(half["control_wraps_s"][0] - WRAP_S) > 2 * STEP
            or half["rising_crossings_after_first_wrap"] < 3):
        raise ValueError("Half-step recovery did not continue switching beyond the wrap.")
    if nominal_dc["status"] != "complete" or nominal_dc["rising_rail_crossings"] < 30:
        raise ValueError("Nominal DC control did not pass.")
    if high_dc["status"] != "convergence_failed" or high_dc["completed_steps"] != 0:
        raise ValueError("High DC control no longer reproduces the startup failure.")


def compare_solver_boundaries(matrices):
    """Compare observed step counts and transitions, not solver roundoff bytes."""
    if set(matrices) != set(SOLVERS):
        raise ValueError("All three explicit solver modes are required.")
    auto = matrices["auto"]
    for mode, cases in matrices.items():
        if set(cases) != set(auto):
            raise ValueError(f"Solver case coverage differs for {mode}.")
        for label, observed in cases.items():
            expected = auto[label]
            for field in ("source_sha256", "step_s", *BOUNDARY_FIELDS):
                if observed[field] != expected[field]:
                    raise ValueError(f"{mode}/{label} disagreed on {field}.")
    return {"solvers": list(SOLVERS), "case_count": len(auto), "boundary_fields": list(BOUNDARY_FIELDS),
            "mode_and_case_results_match": True}


def bench(root, source, *, compare_solvers=False):
    env = {"PATH": os.environ.get("PATH", os.defpath)}
    exact_checkout(root, env)
    original = source.read_bytes()
    if sha256(original).hexdigest() != SOURCE_SHA256 or (root / SOURCE_PATH).read_bytes() != original:
        raise ValueError("Use the byte-identical original CircuitJS VCO.")
    control = b"0 4 10 2 3 0 0.5"
    variants = {
        "original_ramp": (original, 1),
        "half_step_ramp": (unique_edit(original, b" 0.000015625 ", b" 0.0000078125 "), 2),
        "lower_ceiling_ramp": (unique_edit(original, control, b"0 4 10 1.95 2.95 0 0.5"), 1),
        "fixed_3v": (unique_edit(original, control, b"0 0 10 3 0 0 0.5"), 1),
        "fixed_4p9v": (unique_edit(original, control, b"0 0 10 4.9 0 0 0.5"), 1),
    }
    matrices = {}
    with TemporaryDirectory(prefix="circuitjs-vco-wrap-") as directory:
        for mode in (SOLVERS if compare_solvers else ("auto",)):
            cases = {}
            engine_env = dict(env, SOLVER=SOLVERS[mode]) if compare_solvers else env
            for label, (raw, factor) in variants.items():
                path = source if label == "original_ramp" else Path(directory) / (label + ".txt")
                if path != source:
                    path.write_bytes(raw)
                count, step = STEPS * factor, STEP / factor
                cases[label] = {"source_sha256": sha256(raw).hexdigest(), "step_s": step,
                                **summarize(run_engine(root, path, engine_env, steps=count), count, step)}
            check_matrix(cases)
            matrices[mode] = cases
    receipt = {
        "scope": "numerical simulator convergence diagnostic only, not a physical limit or DSP export",
        "engine_sha": ENGINE_SHA, "cases": matrices["auto"],
    }
    if compare_solvers:
        receipt["solver_comparison"] = compare_solver_boundaries(matrices)
        receipt["forced_solver_cases"] = {k: v for k, v in matrices.items() if k != "auto"}
    return receipt


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("pinned_circuitjs_checkout", type=Path)
    ap.add_argument("original", type=Path)
    ap.add_argument("--compare-solvers", action="store_true")
    cli = ap.parse_args()
    print(json.dumps(bench(cli.pinned_circuitjs_checkout.resolve(), cli.original.resolve(), compare_solvers=cli.compare_solvers), indent=2))
