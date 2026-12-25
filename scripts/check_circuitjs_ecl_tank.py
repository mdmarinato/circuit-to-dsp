"""Compare the pinned CircuitJS ECL oscillator to an independent ideal LC period."""

import argparse
from hashlib import sha256
import json
import math
import os
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory

from scripts.check_circuitjs_relaxation_engine import ENGINE_SHA, exact_checkout, run_engine, unique_edit

SOURCE = "ts/public/circuits/eclosc.txt"
SOURCE_SHA256 = "d48a3bbcada0358582509e6ec7f15cbe379b05dd68a4f3ac0c98c303a7075eca"
STEPS = 6000
STEP = .0001
LATE = .4
F_IDEAL = 1 / (2 * math.pi * math.sqrt(.1 * 50e-6))


def summarize(raw, count, step, tank_resistance):
    rows = raw.splitlines()
    if len(rows) != count:
        raise ValueError("Incomplete ECL trace.")
    prior = None
    zero_edges, strong_edges, late_volts = [], [], []
    for index, row in enumerate(rows, 1):
        voltage, separator, current = row.partition("|")
        volts, currents = list(map(float, voltage.split())), list(map(float, current.split()))
        if (not separator or len(volts) != 5 or len(currents) != 38
                or not all(map(math.isfinite, volts + currents))):
            raise ValueError("Unexpected ECL trace record.")
        # Output and LC tank share one wired net. The other dynamic
        # node is the common emitter, not the exposed output.
        t, ground, tank_output, emitter, supply = volts
        if (abs(t - index * step) > 1e-12 or abs(ground) > 1e-10 or abs(supply + 5.2) > 1e-10
                or abs(currents[30] - tank_output / tank_resistance) > 1e-11
                or abs(currents[26] - tank_output / 4474) > 1e-11 or not -1.0 <= emitter <= .05):
            raise ValueError("ECL timing, rail, or independent resistor probes do not match.")
        if t >= LATE:
            late_volts.append(tank_output)
        if prior:
            for level, edges in ((0., zero_edges), (.3, strong_edges)):
                low, high = prior[2], tank_output
                if low < level <= high:
                    edges.append(prior[0] + (t - prior[0]) * (level - low) / (high - low))
        prior = volts
    if not late_volts:
        raise ValueError("Trace has no settled measurement window.")

    def crossings(edges):
        late = [t for t in edges if t >= LATE]
        intervals = [b - a for a, b in zip(late, late[1:])]
        return {"first_rising_s": edges[0] if edges else None, "late_crossings": len(late),
                "late_frequency_hz": 1 / median(intervals) if intervals else None}

    return {"samples": count, "trace_sha256": sha256(raw.encode()).hexdigest(),
            "late_peak_to_peak_v": max(late_volts) - min(late_volts),
            "zero_crossings": crossings(zero_edges), "strong_crossings": crossings(strong_edges)}


def validate(cases):
    for kind in ("original", "half_step", "reset"):
        report = cases[kind]
        values = report["strong_crossings"]
        hz = values["late_frequency_hz"]
        if (values["late_crossings"] < 12 or hz is None or not abs(hz / F_IDEAL - 1) < .002
                or not report["late_peak_to_peak_v"] > 1.):
            raise ValueError("Expected a sustained ECL oscillation near the ideal LC frequency.")
    original, fine, reset, damped = (cases[k] for k in ("original", "half_step", "reset", "damped"))
    if abs(fine["strong_crossings"]["late_frequency_hz"]
           - original["strong_crossings"]["late_frequency_hz"]) >= .03:
        raise ValueError("The half-step steady frequency did not replicate.")
    if reset["strong_crossings"]["first_rising_s"] - original["strong_crossings"]["first_rising_s"] < .04:
        raise ValueError("Expected the actual reset to delay the first 0.3 V rising edge.")
    if (damped["strong_crossings"]["first_rising_s"] is not None
            or damped["late_peak_to_peak_v"] >= .005 or damped["zero_crossings"]["late_crossings"] < 12):
        raise ValueError("The damped tank must still ring weakly without sustained output.")


def bench(root, path):
    env = {"PATH": os.environ.get("PATH", os.defpath)}
    exact_checkout(root, env)
    original = path.read_bytes()
    if sha256(original).hexdigest() != SOURCE_SHA256 or (root / SOURCE).read_bytes() != original:
        raise ValueError("Use the exact original ECL drawing.")
    variants = {
        "original": (original, 1, 4474, False),
        "half_step": (unique_edit(original, b" 0.00009999999999999999 ", b" 0.00005 "), 2, 4474, False),
        "reset": (original, 1, 4474, True),
        "damped": (unique_edit(original, b"r 384 240 384 304 0 4474", b"r 384 240 384 304 0 100"), 1, 100, False),
    }
    result = {}
    with TemporaryDirectory(prefix="circuitjs-ecl-tank-") as directory:
        for case, (source, factor, resistance, reset) in variants.items():
            file = Path(directory) / f"{case}.txt"
            file.write_bytes(source)
            trace = run_engine(root, file, env, steps=STEPS * factor, reset=reset)
            result[case] = {"variant_sha256": sha256(source).hexdigest(), "tank_resistance_ohm": resistance,
                            "step_s": STEP / factor, "reset": reset,
                            **summarize(trace, STEPS * factor, STEP / factor, resistance)}
    validate(result)
    return {"scope": "numerical CircuitJS reference and ideal LC frequency, not hardware or DSP export",
            "engine": ENGINE_SHA, "source_sha256": SOURCE_SHA256, "ideal_lc_frequency_hz": F_IDEAL,
            "cases": result}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("circuitjs_root", type=lambda value: Path(value).resolve())
    parser.add_argument("original", type=lambda value: Path(value).resolve())
    args = parser.parse_args()
    print(json.dumps(bench(args.circuitjs_root, args.original), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
