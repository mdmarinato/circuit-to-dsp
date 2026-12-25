"""Audit long-run switching phase of the pinned CircuitJS example without rendering sound."""

import argparse
from hashlib import sha256
import json
import math
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from scripts.check_bipolar_relaxation_reference import ORIGINAL, SAVED_TIMING, SOURCE_SHA256
from scripts.check_circuitjs_relaxation_engine import (
    ENGINE_SHA, HIGH_RAIL, LOW_RAIL, STEPS, exact_checkout, run_trace, unique_edit,
)

STEP = 1 / 64_000
RATES = (44_100, 48_000, 96_000)
REFINEMENTS = (1, 2, 4, 8)
# One frame at each reference rate is an explicit diagnostic bound, not an export gate.
WINDOW_S = .12


def compare_phase(samples, model=ORIGINAL, initial=SAVED_TIMING, *, step):
    """Pair edges by polarity/ordinal, not nearest time; never mask an extra crossing."""
    if not math.isfinite(step) or step <= 0:
        raise ValueError("Expected a positive finite model step.")
    if not samples or samples[0].output > LOW_RAIL or samples[-1].t < WINDOW_S:
        raise ValueError("Expected a complete low-state startup trace.")
    first = model.first_rise(initial)
    lo, hi = model.thresholds
    rising_to_falling = model.timing_ohms * model.capacitance_f * math.log1p(
        (hi - lo) / (model.high - hi)
    )
    predicted = []
    for cycle in range(math.ceil(WINDOW_S / model.period)):
        for polarity, offset in (("rise", 0.), ("fall", rising_to_falling)):
            edge = first + cycle * model.period + offset
            if edge < WINDOW_S:
                predicted.append((polarity, edge))
    observed = []
    for a, b in zip(samples, samples[1:]):
        if not math.isclose(b.t - a.t, step, rel_tol=1e-7, abs_tol=1e-13):
            raise ValueError("Nonuniform simulator step.")
        if b.t > WINDOW_S:
            break
        if a.output <= LOW_RAIL and b.output >= HIGH_RAIL:
            observed.append(("rise", a.t, b.t))
        elif a.output >= HIGH_RAIL and b.output <= LOW_RAIL:
            observed.append(("fall", a.t, b.t))
    if len(observed) != len(predicted) or len(observed) < 6:
        raise ValueError("Predicted and observed edge counts disagree.")
    distances = []
    signed_midpoints = []
    for (obs_type, left, right), (pred_type, t) in zip(observed, predicted):
        if obs_type != pred_type:
            raise ValueError("Predicted and observed edge polarities disagree.")
        distances.append(max(left - t, t - right, 0.))
        signed_midpoints.append((left + right) / 2 - t)
    return {
        "edges": len(observed),
        "first_bracket_s": list(observed[0][1:]),
        "first_distance_s": distances[0],
        "last_bracket_s": list(observed[-1][1:]),
        "last_distance_s": distances[-1],
        "max_distance_s": max(distances),
        "last_midpoint_error_s": signed_midpoints[-1],
        "beyond_one_frame": {str(rate): sum(x > 1 / rate for x in distances) for rate in RATES},
    }


def bench(root, source):
    env = {"PATH": os.environ.get("PATH", os.defpath)}
    exact_checkout(root, env)
    raw = source.read_bytes()
    if sha256(raw).hexdigest() != SOURCE_SHA256:
        raise ValueError("Use the exact pinned CircuitJS relaxation drawing.")
    cases = {}
    with TemporaryDirectory(prefix="circuitjs-phase-") as tmp:
        for refinement in REFINEMENTS:
            step = STEP / refinement
            path = source
            if refinement != 1:
                path = Path(tmp) / f"step-{refinement}.txt"
                path.write_bytes(unique_edit(raw, b" 0.000015625 ", f" {step:.17g} ".encode("ascii")))
            trace_text, samples = run_trace(root, path, env, steps=STEPS * refinement)
            cases[str(refinement)] = {
                "step_s": step, "source_sha256": sha256(path.read_bytes()).hexdigest(),
                "trace_sha256": sha256(trace_text.encode()).hexdigest(),
                **compare_phase(samples, step=step),
            }
            if refinement == 1:
                reset_substitution = compare_phase(samples, initial=0., step=step)
    return {
        "scope": "numeric ideal-model timing against the original engine, not export or hardware",
        "engine_sha": ENGINE_SHA, "window_s": WINDOW_S, "cases": cases,
        "counterfactual_zero_capacitor_model_on_unmodified_trace": reset_substitution,
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("pinned_circuitjs_checkout", type=Path)
    cli.add_argument("original", type=Path)
    args = cli.parse_args()
    print(json.dumps(bench(args.pinned_circuitjs_checkout.resolve(), args.original.resolve()), indent=2))
