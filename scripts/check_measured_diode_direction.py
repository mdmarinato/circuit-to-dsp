"""Check frozen forward fits on measured diode data and a no-retune reverse bound."""

import argparse
import csv
from hashlib import sha256
import io
import json
import math
from pathlib import Path

import numpy as np

INPUTS = {
    "1n4004_forward.csv": "fa9b50010b3c276aa917238742a2d9d1e02b38139b848358d6fd54ea2f1414b4",
    "sb560_forward.csv": "feea3cec7cd5fa03b12718196ed7623a2a3d1453a630a150ab51ca33fb27a225",
    "sb560_reverse.csv": "86ebe050c7fa3973430373273e139871c10e190dd9cca9735a24342ded5d651f",
}
FORWARD_LIMIT = .020


def read(directory, name):
    with (directory / name).open("rb") as handle:
        data = handle.read(64 * 1024 + 1)
    if sha256(data).hexdigest() != INPUTS[name]:
        raise ValueError("Incorrect pinned measurement bytes: " + name)
    reader = csv.DictReader(io.StringIO(data.decode("utf-8")))
    if reader.fieldnames != ["v_set", "v_meas", "i_meas"]:
        raise ValueError("Unexpected measurement columns.")
    return {index: (float(record["v_meas"]), float(record["i_meas"]))
            for index, record in enumerate(reader, 2)}


def fit(current, voltage):
    def solve(log_is):
        basis = np.column_stack((np.log1p(current * np.exp(-log_is)), current))
        candidates = []
        both = np.linalg.lstsq(basis, voltage, rcond=None)[0]
        if np.all(both >= 0):
            candidates.append(both)
        for index in (0, 1):
            column = basis[:, index]
            coefficient = max(0., (column @ voltage) / (column @ column))
            boundary = np.zeros(2)
            boundary[index] = coefficient
            candidates.append(boundary)
        w = min(candidates, key=lambda candidate: np.linalg.norm(basis @ candidate - voltage))
        error = basis @ w - voltage
        return float(error @ error), w

    grid = np.linspace(-45, math.log(.1), 2049)
    middle = int(np.argmin([solve(x)[0] for x in grid]))
    if not 0 < middle < len(grid) - 1:
        raise ValueError("Fit has no interior search point.")
    left, right = grid[middle - 1], grid[middle + 1]
    tail = (math.sqrt(5) - 1) / 2
    for _ in range(100):
        a, b = right - tail * (right - left), left + tail * (right - left)
        if solve(a)[0] <= solve(b)[0]:
            right = b
        else:
            left = a
    center = (left + right) / 2
    a, rs = solve(center)[1]
    if a <= 0:
        raise ValueError("Nonphysical model slope.")
    return float(a), math.exp(center), float(rs)


def forward(rows):
    selected = sorted((i, line, v) for line, (v, i) in rows.items()
                      if math.isfinite(v) and v > 0 and 50e-6 <= i <= .005)
    train = selected[::2]
    if len(train) < 11:
        raise ValueError("Too few training points.")
    test = [row for row in selected[1::2] if train[0][0] <= row[0] <= train[-1][0]]
    if len(test) < 10:
        raise ValueError("Too few interior held-out points.")
    ti, _, tv = np.array(train).T
    vi, lines, vv = np.array(test).T
    a, saturation, rs = fit(ti, tv)
    estimate = a * np.log1p(vi / saturation) + rs * vi
    errors = vv - estimate
    reverse_control = float(np.min(abs(vv + estimate)))
    # Keep the worst acquisition in the result and inspect immediately
    # adjacent acquisition rows without excluding or refitting anything.
    worst = int(np.argmax(abs(errors)))
    line = int(lines[worst])
    prev_v, prev_i = rows[line - 1]
    this_v, this_i = rows[line]
    next_v, next_i = rows[line + 1]
    peak = float(abs(errors[worst]))
    if reverse_control <= FORWARD_LIMIT:
        raise ValueError("The polarity control unexpectedly met the forward limit.")
    return {
        "a_v": a, "is_a": saturation, "rs_ohm": rs, "training_count": len(train),
        "holdout_count": len(test), "peak_error_v": peak, "rms_error_v": float(np.sqrt(np.mean(errors ** 2))),
        "limit_v": FORWARD_LIMIT, "passed": peak <= FORWARD_LIMIT,
        "polarity_control_min_error_v": reverse_control,
        "worst_line": line, "signed_error_v": float(errors[worst]),
        "adjacent_voltage_increases": prev_v < this_v < next_v,
        "preceding_current_ratio": this_i / prev_i, "following_current_ratio": next_i / this_i,
    }


def inspect(directory):
    silicon, schottky = (forward(read(directory, name))
                         for name in ("1n4004_forward.csv", "sb560_forward.csv"))
    reverse = read(directory, "sb560_reverse.csv")
    at_bias = [abs(i) for v, i in reverse.values() if math.isfinite(i) and i < 0 and -20.1 <= v <= -.4]
    if len(at_bias) < 30:
        raise ValueError("Too few measured reverse points.")
    saturation = schottky["is_a"]
    # For the fitted simple Shockley law with nonnegative series resistance,
    # reverse current magnitude cannot exceed the forward-fitted Is.
    min_error = min(at_bias) - saturation
    return {
        "scope": "measured component comparison, not an as-built effect or product calibration",
        "pinned_input_sha256": INPUTS,
        "silicon_forward": silicon, "schottky_forward": schottky,
        "schottky_reverse_no_retune": {
            "points": len(at_bias), "observed_magnitude_min_a": min(at_bias),
            "observed_magnitude_max_a": max(at_bias), "model_magnitude_bound_a": saturation,
            "points_exceeding_bound": sum(current > saturation for current in at_bias),
            "min_abs_error_lower_bound_a": max(0., min_error),
        },
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_directory", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(inspect(args.csv_directory), indent=2, allow_nan=False))
    except (ValueError, OSError) as exc:
        parser.exit(1, f"Measurement audit refused: {exc}\n")
