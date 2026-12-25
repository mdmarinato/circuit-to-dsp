"""Audit a pinned F540 two-channel voltage recording without redistributing it."""

import argparse
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path

import numpy as np

from circuit2dsp.converter import analyze_netlist
from scripts.report_rc_fidelity import FS, impulse
from scripts.spice_decks import ac_responses

SOURCE_SHA256 = "1613c750fbed7c3692198a6257e815023b08f1261b88da7b18700cddb193cf66"
SOURCE_COMMIT = "807bf4fea739b19c90d573e3e3351e986988d64a"
TONES = np.array([500., 5000.])
HEADER = ["", "time (s)", "Channel 1 (V)", "Channel 2 (V)"]


def read(raw):
    if sha256(raw).hexdigest() != SOURCE_SHA256:
        raise ValueError("Use the exact F540 high-pass recording.")
    rows = csv.reader(StringIO(raw.decode("ascii"), newline=""), strict=True)
    if next(rows, None) != HEADER:
        raise ValueError("Unexpected acquisition columns.")
    data = []
    for index, row in enumerate(rows):
        if len(row) != 4 or row[0] != str(index):
            raise ValueError("Acquisition row is missing or out of order.")
        data.append(tuple(map(float, row[1:])))
    x = np.asarray(data)
    if (x.shape != (2500, 3) or not np.isfinite(x).all()
            or not np.allclose(x[:, 0], -.01252 + np.arange(2500) * 1e-5, atol=1e-12, rtol=0)):
        raise ValueError("Unexpected time base or channel data.")
    return x


def phasors(rows):
    """Fit both fixed tones and DC, without interpolating samples or shifting channels."""
    t, ch1, ch2 = rows.T
    angle = 2 * np.pi * t[:, None] * TONES
    design = np.column_stack((np.ones(len(t)), np.cos(angle), np.sin(angle)))
    channels = np.column_stack((ch1, ch2))
    coefficients, _, rank, _ = np.linalg.lstsq(design, channels, rcond=None)
    if rank != 5 or not np.isfinite(coefficients).all():
        raise ValueError("Degenerate two-tone record.")
    response = coefficients[1:3] - 1j * coefficients[3:5]
    if np.min(np.abs(response)) < .01:
        raise ValueError("Expected signal above 10 mV in both acquisition channels.")
    return response[:, 1] / response[:, 0], np.sqrt(np.mean((channels - design @ coefficients)**2, axis=0))


def cutoff_from_magnitude(frequency, gain):
    if not np.isfinite(gain) or not 0 < gain < 1:
        raise ValueError("A passive high-pass fit needs an attenuated calibration tone.")
    return float(frequency * np.sqrt(gain**-2 - 1))


def differences(predicted, measured):
    ratio = predicted / measured
    return {"gain_db": (20 * np.log10(np.abs(ratio))).tolist(),
            "phase_deg": np.angle(ratio, deg=True).tolist()}


def check(raw):
    data = read(raw)
    calibration, cal_residual = phasors(data[:1250])
    holdout, holdout_residual = phasors(data[1250:])
    # Choose R as an arbitrary normalization, not a measured part value.
    # Only tau is identified; fit only the first half's 500 Hz magnitude.
    fc = cutoff_from_magnitude(TONES[0], abs(calibration[0]))
    cap = 1 / (2 * np.pi * 1000 * fc)
    hp = f".netlist\nC1 in out {cap:.16f}\nR1 out 0 1000\n.end"
    lp = f".netlist\nR1 in out 1000\nC1 out 0 {cap:.16f}\n.end"
    analog = ac_responses({"fitted_hp": hp, "wrong_lp": lp}, TONES)
    spice, wrong = (np.asarray(analog[key]) for key in ("fitted_hp", "wrong_lp"))
    source = analyze_netlist(hp.encode())["source"]
    voltage_samples, kernel = impulse(source)
    mapped = FS / np.pi * np.arctan(np.pi * TONES / FS)

    def discrete(frequency):
        return np.exp(-2j * np.pi * frequency[:, None] * np.arange(len(voltage_samples)) / FS) @ voltage_samples

    return {"scope": "exploratory numerical audit of one physical capture; not Gate 6 acceptance",
            "source_commit": SOURCE_COMMIT, "source_sha256": SOURCE_SHA256, "sample_rows": len(data),
            "measured_sample_rate_hz": 100000, "tones_hz": TONES.tolist(),
            "calibration_rows": [0, 1249], "comparison_rows": [1250, 2499],
            "derived_cutoff_hz": fc, "normalizing_r_ohm": 1000, "derived_c_farads": cap,
            "calibration_channel_residual_rms_v": cal_residual.tolist(),
            "comparison_channel_residual_rms_v": holdout_residual.tolist(),
            "measured_gain_db": (20 * np.log10(np.abs(holdout))).tolist(),
            "measured_phase_deg": np.angle(holdout, deg=True).tolist(),
            "spice_vs_measured": differences(spice, holdout),
            "compiled_vult_vs_measured_at_literal_hz": differences(discrete(TONES), holdout),
            "compiled_vult_vs_spice_at_mapped_hz": differences(discrete(mapped), spice),
            "compiled_vult_vs_measured_at_mapped_hz": differences(discrete(mapped), holdout),
            "wrong_lowpass_vs_measured": differences(wrong, holdout),
            "wrong_channel_direction_vs_prediction": differences(spice, 1 / holdout),
            "netlist_sha256": sha256(hp.encode()).hexdigest(), "compiled_kernel_sha256": kernel,
            "physical_gate_passed": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    args = parser.parse_args()
    with args.capture.open("rb") as stream:
        print(json.dumps(check(stream.read(200001)), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
