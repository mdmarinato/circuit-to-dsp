"""Extract step metrics from a normalized scope CSV without awarding acceptance."""

import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts.inspect_gate6_scope_csv import read_scope_capture


def plateau_levels(t, voltage):
    return float(np.mean(voltage[t < .001])), float(np.mean(voltage[t > t[-1] - .001]))


def rising_crossing(t, voltage, low, high, fraction, channel):
    threshold = low + (high - low) * fraction
    above = voltage >= threshold
    indices = np.flatnonzero(above[1:] != above[:-1])
    if len(indices) != 1 or above[0]:
        raise ValueError(f"{channel} must have one rising {fraction:.0%} crossing.")
    i = indices[0]
    return float(t[i] + (t[i + 1] - t[i]) * (threshold - voltage[i])
                 / (voltage[i + 1] - voltage[i]))


def inspect_step(path):
    return inspect_capture(read_scope_capture(path))


def inspect_capture(capture):
    raw, time, vin, vout, span, sample_rate = capture
    if sample_rate < 1_000_000 * (1 - 1e-8):
        raise ValueError("Step capture requires at least 1 Msample/s.")
    if span < .006 - 1e-12:
        raise ValueError("Step capture requires at least 2 ms before and 4 ms after the edge.")
    t = time - time[0]
    start_in, end_in = plateau_levels(t, vin)
    start_out, end_out = plateau_levels(t, vout)
    delta_in, delta_out = end_in - start_in, end_out - start_out
    if min(delta_in, delta_out) <= 1e-9:
        raise ValueError("Both channels need a measurable positive voltage step.")
    center = rising_crossing(t, vin, start_in, end_in, .5, "IN")
    if center < .002 - 1e-12 or t[-1] - center < .004 - 1e-12:
        raise ValueError("Step capture requires at least 2 ms before and 4 ms after the edge.")
    t10 = rising_crossing(t, vout, start_out, end_out, .1, "OUT")
    t90 = rising_crossing(t, vout, start_out, end_out, .9, "OUT")
    if t90 <= t10:
        raise ValueError("Output crossings are out of order.")

    return {
        "scope": "uncalibrated_step_metrics_only",
        "acceptance": "not_assessed",
        "csv_sha256": sha256(raw).hexdigest(),
        "samples": len(t),
        "sample_rate_hz": float(sample_rate),
        "in_step_midpoint_s": center + float(time[0]),
        "in_plateau_v": [start_in, end_in],
        "out_plateau_v": [start_out, end_out],
        "final_ratio": delta_out / delta_in,
        "out_rise_time_10_90_s": t90 - t10,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(inspect_step(args.csv), indent=2, allow_nan=False))
    except (OSError, ValueError, csv.Error) as error:
        parser.exit(1, f"Capture rejected: {error}\n")


if __name__ == "__main__":
    main()
