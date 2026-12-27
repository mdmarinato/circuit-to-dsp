"""Read a pinned CircuitJS relaxation drawing with the official numeric trace tool."""
import argparse
from dataclasses import dataclass
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import statistics
import subprocess
from tempfile import TemporaryDirectory

from scripts.check_bipolar_relaxation_reference import ORIGINAL, SAVED_TIMING, SOURCE_SHA256

ENGINE_SHA = "602b43ac2c3b17ca7afcd6a2649ead84bec6054f"
STEPS = 8192
LOW_RAIL, HIGH_RAIL = -10., 10.


@dataclass(frozen=True)
class Sample:
    t: float
    ground: float
    timing: float
    feedback: float
    output: float


def parse_trace(text, expected_steps):
    rows = text.splitlines()
    if len(rows) != expected_steps:
        raise ValueError("Simulator trace omitted or added time steps.")
    samples = []
    for row in rows:
        state, delimiter, currents = row.partition("|")
        if not delimiter or len(state.split()) != 5 or len(currents.split()) != 12:
            raise ValueError("Unexpected trace record for the pinned four-node drawing.")
        values = tuple(map(float, state.split()))
        if not all(map(math.isfinite, (*values, *map(float, currents.split())))):
            raise ValueError("Nonfinite simulator state.")
        sample = Sample(*values)
        if (abs(sample.ground) > 1e-9 or abs(sample.feedback - sample.output / 2) > 1e-8
                or sample.t <= (samples[-1].t if samples else 0)):
            raise ValueError("Ground, feedback-divider, or time-axis check failed.")
        samples.append(sample)
    return samples


def summary(samples):
    positive = next((p.t for p in samples if p.output >= HIGH_RAIL), None)
    negative = next((p.t for p in samples if p.output <= LOW_RAIL), None)
    rises = [(a.t, b.t) for a, b in zip(samples, samples[1:])
             if a.output <= LOW_RAIL and b.output >= HIGH_RAIL]
    if positive is None or negative is None or len(rises) < 3:
        raise ValueError("Trace did not establish repeated full negative-to-positive switching.")
    periods = [b[1] - a[1] for a, b in zip(rises, rises[1:])]
    return {
        "sample_count": len(samples), "end_s": samples[-1].t,
        "first_output_v": samples[0].output, "first_timing_v": samples[0].timing,
        "first_positive_rail_sample_s": positive, "first_negative_rail_sample_s": negative,
        "first_full_rising_bracket_s": list(rises[0]), "full_rising_edges": len(rises),
        "frequency_hz": 1 / statistics.mean(periods),
    }


def exact_checkout(root, env):
    def git(*args):
        return subprocess.run(["git", "-C", str(root), *args],
                              env=env, text=True, capture_output=True, check=True, timeout=15).stdout.strip()
    if git("rev-parse", "HEAD") != ENGINE_SHA or git("status", "--porcelain", "--untracked-files=no"):
        raise ValueError("Use the exact CircuitJS1 revision with no tracked edits.")
    flagged = git("ls-files", "-v").splitlines()
    if any(row and (row[0] == "S" or row[0].islower()) for row in flagged):
        # Sparse-checked paths are skipped by design; only the full TS source
        # and actual harness are executed and must be verified and tracked.
        for row in flagged:
            if row and (row[0] == "S" or row[0].islower()) and row[2:].startswith(("ts/", "cxx/tools/")):
                raise ValueError("A simulator source path is hidden from the checkout check.")
    upstream = root / "ts/public/circuits/relaxosc.txt"
    if sha256(upstream.read_bytes()).hexdigest() != SOURCE_SHA256:
        raise ValueError("Original drawing digest does not match.")


def run_engine(root, source, env, *, steps, reset=False):
    loader = root / "ts/node_modules/tsx/dist/loader.mjs"
    if not loader.is_file():
        raise ValueError("Install the pinned CircuitJS1 dependencies in ts/ and cxx/tools/ first.")
    e = dict(env, RESET="1") if reset else env
    run = subprocess.run(["node", "--import", str(loader), "tools/simtrace.ts", str(source), str(steps)],
                         cwd=root / "cxx", env=e, text=True, capture_output=True,
                         check=True, timeout=30)
    return run.stdout


def run_trace(root, source, env, *, steps=STEPS, reset=False):
    raw = run_engine(root, source, env, steps=steps, reset=reset)
    return raw, parse_trace(raw, steps)


def trace(root, source, env, *, reset=False):
    raw_trace, samples = run_trace(root, source, env, reset=reset)
    result = summary(samples)
    return {"source_sha256": sha256(source.read_bytes()).hexdigest(),
            "trace_sha256": sha256(raw_trace.encode()).hexdigest(), "explicit_reset": reset, **result}


def unique_edit(raw, old, new):
    if raw.count(old) != 1:
        raise ValueError("Source control cannot be applied uniquely.")
    return raw.replace(old, new)


def bench(root, path):
    # No ambient AUDIOOUT, SOLVER, TOGGLE, NODE_OPTIONS, or reset switch.
    env = {"PATH": os.environ.get("PATH", os.defpath)}
    exact_checkout(root, env)
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != SOURCE_SHA256:
        raise ValueError("Use the exact CircuitJS relaxation drawing.")
    variants = {
        "half_step": unique_edit(raw, b" 0.000015625 ", b" 0.0000078125 "),
        "doubled_capacitor": unique_edit(raw, b" 4e-7 -1.5681323209337186", b" 8e-7 -1.5681323209337186"),
        "zero_capacitor_only": unique_edit(raw, b" 4e-7 -1.5681323209337186", b" 4e-7 0"),
    }
    cases = {"original": trace(root, path, env), "original_full_reset": trace(root, path, env, reset=True)}
    with TemporaryDirectory(prefix="circuitjs-numeric-") as tmp:
        for name, altered in variants.items():
            source = Path(tmp) / (name + ".txt")
            source.write_bytes(altered)
            cases[name] = trace(root, source, env)
    original, reset, fine, wide, zero = cases.values()
    assert original["first_output_v"] < LOW_RAIL and zero["first_output_v"] < LOW_RAIL
    assert abs(reset["first_output_v"]) < 1
    assert .025 < reset["first_positive_rail_sample_s"] < .045
    assert .002 < zero["first_positive_rail_sample_s"] < .004
    assert reset["first_positive_rail_sample_s"] - zero["first_positive_rail_sample_s"] > .020
    ideal = {"saved_first_rise_s": ORIGINAL.first_rise(SAVED_TIMING),
             "forced_low_zero_cap_first_rise_s": ORIGINAL.first_rise(0),
             "frequency_hz": 1 / ORIGINAL.period}
    original_error = abs(original["first_full_rising_bracket_s"][1] - ideal["saved_first_rise_s"])
    fine_error = abs(fine["first_full_rising_bracket_s"][1] - ideal["saved_first_rise_s"])
    assert fine_error < original_error < 50e-6
    assert abs(fine["frequency_hz"] - ideal["frequency_hz"]) < .5
    assert abs(wide["frequency_hz"] * 2 - fine["frequency_hz"]) < .01
    assert abs(wide["first_positive_rail_sample_s"] / fine["first_positive_rail_sample_s"] - 2) < .01
    return {"scope": "untouched external drawing measured in its original engine; no conversion or audio",
            "engine_sha": ENGINE_SHA, "rail_threshold_v": HIGH_RAIL,
            "ideal_comparator": ideal, "cases": cases}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pinned_circuitjs_checkout", type=Path)
    parser.add_argument("original", type=Path)
    args = parser.parse_args()
    print(json.dumps(bench(args.pinned_circuitjs_checkout.resolve(), args.original.resolve()), indent=2))


if __name__ == "__main__":
    main()
