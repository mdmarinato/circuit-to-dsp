"""Extract two-channel AC measurements; never award physical acceptance."""

import argparse
import csv
from hashlib import sha256
import io
import json
import math
from pathlib import Path

import numpy as np

HEADER = ["time_s", "in_v", "out_v"]
MAX_BYTES = 64 * 1024 * 1024
MAX_ROWS = 1_000_000
FREQUENCIES = (100, 300, 700, 1100, 1600, 2000, 2500, 3000, 6000, 12000)


def read_scope_capture(path):
    with path.open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("CSV exceeds the 64 MiB limit.")
    rows = csv.reader(io.StringIO(raw.decode("utf-8"), newline=""), strict=True)
    if next(rows, None) != HEADER:
        raise ValueError("CSV header must be exactly time_s,in_v,out_v.")
    data = []
    for line, row in enumerate(rows, 2):
        if line > MAX_ROWS + 1:
            raise ValueError("Capture exceeds one million samples.")
        if len(row) != 3:
            raise ValueError(f"Row {line} must contain exactly three values.")
        try:
            values = tuple(float(value) for value in row)
        except ValueError as error:
            raise ValueError(f"Row {line} is not numeric.") from error
        if not all(map(math.isfinite, values)) or max(map(abs, values[1:])) > 100:
            raise ValueError(f"Row {line} is nonfinite or outside the voltage envelope.")
        data.append(values)
    if len(data) < 3:
        raise ValueError("Capture requires at least three samples.")
    t, vin, vout = np.asarray(data).T
    with np.errstate(over="ignore", invalid="ignore"):
        dt = np.diff(t)
        span = t[-1] - t[0]
    if not np.isfinite(span) or not np.all(np.isfinite(dt)) or not np.all(dt > 0):
        raise ValueError("Time axis must be increasing and finite.")
    median = np.median(dt)
    if np.any(dt < .99 * median) or np.any(dt > 1.01 * median):
        raise ValueError("Time axis must be increasing and uniform to within 1%.")
    with np.errstate(over="ignore"):
        sample_rate = 1 / median
    if not np.isfinite(sample_rate):
        raise ValueError("Capture sample rate must be finite.")
    return raw, t, vin, vout, span, sample_rate


def voltage_samples_sha256(vin, vout):
    """Identify exact ordered channel pairs independently of timestamps and CSV formatting."""
    # The reader already verifies finiteness. Normalize signed zero and byte order.
    pairs = np.column_stack((vin, vout)) + 0.0
    canonical = np.ascontiguousarray(pairs, dtype="<f8")
    return sha256(memoryview(canonical).cast("B")).hexdigest()


def inspect(path, frequency_hz):
    if not math.isfinite(frequency_hz) or not any(
        abs(frequency_hz - nominal) <= 0.005 * nominal for nominal in FREQUENCIES
    ):
        raise ValueError("Frequency is not within 0.5% of a declared bench point.")
    raw, t, vin, vout, span, sample_rate = read_scope_capture(path)
    if span < (20 - 1e-8) / frequency_hz:
        raise ValueError("Capture requires at least 20 measured cycles.")
    if sample_rate < 200_000 * (1 - 1e-8) or sample_rate < 16 * frequency_hz:
        raise ValueError("Capture requires 200 ksample/s and at least 16 samples per cycle.")
    relative = t - t[-1]
    use = relative > -15 / frequency_hz
    angle = (2 * np.pi * frequency_hz) * relative[use]
    design = np.column_stack((np.ones(sum(use)), np.cos(angle), np.sin(angle)))
    channels = np.column_stack((vin[use], vout[use]))
    coefficients, _, rank, _ = np.linalg.lstsq(design, channels, rcond=None)
    phasors = coefficients[1] - 1j * coefficients[2]
    if rank != 3 or np.min(np.abs(phasors)) <= 1e-9:
        raise ValueError("Input or output fundamental is not measurable.")
    residual = np.sqrt(np.mean((channels - design @ coefficients) ** 2, axis=0))
    relative_residual = 100 * residual / (np.abs(phasors) / math.sqrt(2))
    ratio = phasors[1] / phasors[0]
    return {
        "scope": "uncalibrated_capture_analysis_only",
        "acceptance": "not_assessed",
        "csv_sha256": sha256(raw).hexdigest(),
        "voltage_samples_sha256": voltage_samples_sha256(vin, vout),
        "frequency_hz": frequency_hz,
        "sample_rate_hz": float(sample_rate),
        "samples": len(t),
        "window_samples": int(sum(use)),
        "gain_db": float(20 * np.log10(abs(ratio))),
        "phase_deg": float(np.angle(ratio, deg=True)),
        "in_vpp": float(2 * abs(phasors[0])),
        "out_vpp": float(2 * abs(phasors[1])),
        "residual_rms_v": dict(zip(HEADER[1:], map(float, residual), strict=True)),
        "residual_to_fundamental_rms_pct": dict(
            zip(HEADER[1:], map(float, relative_residual), strict=True)),
    }


def compare_loopback(path, loopback, frequency_hz):
    """Remove a separately acquired channel mismatch at the same frequency."""
    capture = inspect(path, frequency_hz)
    calibration = inspect(loopback, frequency_hz)
    if capture["csv_sha256"] == calibration["csv_sha256"]:
        raise ValueError("Capture and loopback must be distinct acquisitions.")
    if capture["voltage_samples_sha256"] == calibration["voltage_samples_sha256"]:
        raise ValueError("Capture and loopback contain identical voltage samples; use distinct acquisitions.")
    phase_difference = capture["phase_deg"] - calibration["phase_deg"]
    return {
        "scope": "same_frequency_loopback_correction_only",
        "acceptance": "not_assessed",
        "capture": capture,
        "loopback": calibration,
        "corrected_gain_db": capture["gain_db"] - calibration["gain_db"],
        "corrected_phase_deg": (phase_difference + 180) % 360 - 180,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--frequency-hz", type=float, required=True,
                        help="independently measured stimulus frequency")
    parser.add_argument("--loopback", type=Path,
                        help="separate same-frequency, same-range loopback CSV")
    args = parser.parse_args()
    try:
        report = (compare_loopback(args.csv, args.loopback, args.frequency_hz)
                  if args.loopback else inspect(args.csv, args.frequency_hz))
        print(json.dumps(report, indent=2, allow_nan=False))
    except (OSError, ValueError, csv.Error) as error:
        parser.exit(1, f"Capture rejected: {error}\n")


if __name__ == "__main__":
    main()
