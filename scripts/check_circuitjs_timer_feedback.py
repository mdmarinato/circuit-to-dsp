"""Measure the original CircuitJS 555 output-feedback topology numerically."""

import argparse
from hashlib import sha256
import json
import math
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from scripts.check_circuitjs_relaxation_engine import ENGINE_SHA, exact_checkout, run_engine, unique_edit

SOURCE_SHA256 = "3b06c96614a7414c7c9fd572d4865f96f10f56d53e5e2c17b44ef9e1040e59da"
STEP_S = 5e-6
STEPS = 6000
VCC = 10.
CAPACITANCE = 300e-9
FEEDBACK_OHMS = 10000. + 1.  # 10k outside and the model's stated 1Ω output resistance.
INITIAL_V = .001


def oracle(bias_ohms):
    """Independent RC law: the cap sees VCC via bias and OUT via feedback."""
    if not math.isfinite(bias_ohms) or not bias_ohms > 0.:
        raise ValueError("Expected a finite positive bias resistance.")
    tau = CAPACITANCE / (1 / FEEDBACK_OHMS + 1 / bias_ohms)
    low_target = VCC * FEEDBACK_OHMS / (bias_ohms + FEEDBACK_OHMS)
    upper, lower = 2 * VCC / 3, VCC / 3
    high_s = tau * math.log((VCC - lower) / (VCC - upper))
    first_fall = tau * math.log((VCC - INITIAL_V) / (VCC - upper))
    low_s = None if low_target >= lower else tau * math.log((upper - low_target) / (lower - low_target))
    return {"first_fall_s": first_fall, "steady_high_s": high_s, "steady_low_s": low_s,
            "low_target_v": low_target, "critical_bias_ohms": 2 * FEEDBACK_OHMS}


def measure(raw, steps):
    lines = raw.splitlines()
    if len(lines) != steps:
        raise ValueError("Incomplete timer trace.")
    rises, falls = [], []
    previous = None
    for index, line in enumerate(lines, 1):
        state, separator, branch = line.partition("|")
        if not separator or len(state.split()) != 7 or len(branch.split()) != 18:
            raise ValueError("Unexpected timer trace row shape.")
        values = [float(x) for x in state.split() + branch.split()]
        if not all(map(math.isfinite, values)):
            raise ValueError("Nonfinite timer trace.")
        t, ground, timing, supply, output, discharge, control = values[:7]
        if (not math.isclose(t, index * STEP_S, abs_tol=1e-12, rel_tol=0.)
                or abs(ground) > 1e-9 or abs(supply - VCC) > 1e-9
                or abs(discharge) > 1e-8 or abs(control - 2 * VCC / 3) > .001
                or not 0. <= timing <= VCC
                or not (-.002 <= output <= .002 or 9.998 <= output <= 10.002)):
            raise ValueError("Unexpected time grid or timer node mapping.")
        high = output > VCC / 2
        if high != previous and previous is not None:
            pv, pc = prior
            threshold = pc / 2 if high else pc
            # The model reads the previous capacitor and control values at
            # the beginning of each time step; do not use post-switch voltage.
            if index > 2 and abs(pv - threshold) > .016:
                raise ValueError("Transition is inconsistent with the previous comparator state.")
            if index > 2 and ((high and pv >= threshold) or (not high and pv <= threshold)):
                raise ValueError("Comparator changed state on the wrong side of its threshold.")
            (rises if high else falls).append(t)
        previous, prior = high, (timing, control)
    return {"rises_s": rises, "falls_s": falls, "end_timing_v": timing, "end_high": previous}


def validate(observed, expected):
    rises, falls = observed["rises_s"], observed["falls_s"]
    if not rises or not falls or abs(rises[0] - 2 * STEP_S) > 1e-12:
        raise ValueError("Missing startup transitions.")
    if abs(falls[0] - expected["first_fall_s"]) > 20e-6:
        raise ValueError("First falling edge missed the independent RC window.")
    if expected["steady_low_s"] is None:
        if len(rises) != 1 or len(falls) != 1 or observed["end_high"]:
            raise ValueError("The above-trigger-floor negative control unexpectedly retriggered.")
        if abs(observed["end_timing_v"] - expected["low_target_v"]) > .001:
            raise ValueError("The negative control did not settle to the independent floor.")
        return
    if min(len(rises), len(falls)) < 3 or not 0 <= len(rises) - len(falls) <= 1:
        raise ValueError("Expected repeated alternating comparator transitions.")
    for rise, fall in zip(rises[1:], falls[1:]):
        if abs(fall - rise - expected["steady_high_s"]) > 20e-6:
            raise ValueError("Steady high duration missed the independent RC window.")
    for fall, next_rise in zip(falls, rises[1:]):
        if abs(next_rise - fall - expected["steady_low_s"]) > 25e-6:
            raise ValueError("Steady low duration missed the independent RC window.")


def bench(root, source):
    env = {"PATH": os.environ.get("PATH", os.defpath)}
    exact_checkout(root, env)
    original = source.read_bytes()
    if (sha256(original).hexdigest() != SOURCE_SHA256 or
            (root / "ts/public/circuits/555square.txt").read_bytes() != original):
        raise ValueError("Use the exact original 555 square drawing.")
    cases = {}
    with TemporaryDirectory(prefix="circuitjs-timer-feedback-") as tmp:
        for bias in (1_000_000, 10_000):
            variant = source
            if bias != 1_000_000:
                variant = Path(tmp) / "lower-bias-resistance.txt"
                variant.write_bytes(unique_edit(original, b"112 64 0 1000000", b"112 64 0 10000"))
            raw = run_engine(root, variant, env, steps=STEPS)
            expected, observed = oracle(bias), measure(raw, STEPS)
            validate(observed, expected)
            cases[str(bias)] = {
                "source_sha256": sha256(variant.read_bytes()).hexdigest(),
                "trace_sha256": sha256(raw.encode()).hexdigest(),
                "expected": expected, "observed": observed,
            }
    return {"scope": "numerical same-engine timing, not an export or a physical 555 test",
            "engine_sha": ENGINE_SHA, "step_s": STEP_S, "steps_per_case": STEPS, "cases": cases}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pinned_circuitjs_checkout", type=Path)
    parser.add_argument("original", type=Path)
    args = parser.parse_args()
    print(json.dumps(bench(args.pinned_circuitjs_checkout.resolve(), args.original.resolve()), indent=2))
