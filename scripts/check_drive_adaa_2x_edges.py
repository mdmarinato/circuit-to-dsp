"""Independent nonperiodic voltage-step stress for the causal 2× ADAA lab."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from scripts.check_drive_adaa_2x_holdout import native_dc
from scripts.check_drive_adaa_2x_stream import build, render

LIMITS = {"refinement_max_v": 1e-5, "stream_error_max_v": 2e-5,
          "crossing_nominal_frames": 127, "crossing_tolerance_frames": 2,
          "overshoot_fraction_max": .18, "settling_band_fraction": .01,
          "settling_max_frames": 256, "zero_tail_max_v": 1e-6}
# Preregistered: 48 kHz, 256 quiet, +0.90 ×384, −0.65 ×384,
# 101-point ramp through +0.30, +1.20 ×9, 384 quiet.
X = np.r_[np.zeros(256), np.full(384, .90), np.full(384, -.65),
          np.linspace(-.65, .30, 101), np.full(9, 1.20), np.zeros(384)]
STEP_STARTS = (256, 640)
ZERO_START = 256 + 384 + 384 + 101 + 9


def independent_reference(table):
    # Reconstruct the frozen normalized coefficients; independently use
    # linear causal convolution, not the product ring or periodic FFT path.
    taps = .5 * np.sinc(.5 * (np.arange(255) - 127)) * np.kaiser(255, 8.6)
    taps /= taps.sum()
    high = np.zeros(2 * len(X))
    high[::2] = X
    voltage = np.convolve(high, taps * 2, mode="full")[:len(high)]
    a = np.r_[0., voltage[:-1]]
    b = voltage
    vin, vout = table
    lo, hi = np.minimum(a, b), np.maximum(a, b)
    if np.min(lo) < vin[0] or np.max(hi) > vin[-1]:
        raise ValueError("The filter trajectory leaves the native DC table.")
    # Exact antiderivative of each linear ngspice DC table interval.
    widths = np.diff(vin)
    slope = np.diff(vout) / widths
    prefix = np.r_[0., np.cumsum(widths * (vout[:-1] + vout[1:]) / 2)]

    def primitive(x):
        index = np.searchsorted(vin, x, side="right").clip(1, len(vin)-1) - 1
        distance = x - vin[index]
        return prefix[index] + distance * (vout[index] + distance * slope[index] / 2)

    different = hi-lo > 1e-8
    nonlinear = np.interp((lo+hi)*.5, vin, vout)
    nonlinear[different] = (primitive(hi[different]) - primitive(lo[different])) / (hi[different]-lo[different])
    return np.convolve(nonlinear, taps, mode="full")[:len(high)][::2]


def edge_metrics(output, table):
    rows = []
    for start, a, b in zip(STEP_STARTS, (0., .9), (.9, -.65)):
        before, after = np.interp((a, b), *table)
        fraction = (output[start:start+384] - before) / (after-before)
        hits = np.flatnonzero(fraction >= .5)
        if not len(hits) or hits[0] == 0:
            raise ValueError("No bounded half-step crossing.")
        n = hits[0]
        crossing = float(n - 1 + (.5-fraction[n-1]) / (fraction[n]-fraction[n-1]))
        deviations = np.flatnonzero(abs(fraction - 1.) > LIMITS["settling_band_fraction"])
        rows.append({"start_frame": start, "from_v": a, "to_v": b,
                     "half_step_crossing_frames": crossing,
                     "overshoot_fraction": float(max(0, np.max(fraction)-1)),
                     "settling_frames": int(deviations[-1]+1) if len(deviations) else 0})
    return rows


def require_trace(label, trace):
    if trace.shape != X.shape or trace.ndim != 1 or not np.isfinite(trace).all():
        raise ValueError(f"{label} must provide exactly {len(X)} finite one-dimensional samples.")


def check():
    coarse, fine = native_dc(.005), native_dc(.0025)
    reference_coarse = independent_reference(coarse)
    reference = independent_reference(fine)
    with TemporaryDirectory(prefix="c2d-adaa-edges-") as folder:
        lib, compiled_hash = build(Path(folder))
        state = lib.stream_create()
        if not state:
            raise MemoryError("Cannot allocate the laboratory stream.")
        try:
            result = render(lib, state, X, (64,))
            lib.stream_reset(state)
            irregular = render(lib, state, X, (7, 113, 2, 64, 11, 1, 131))
        finally:
            lib.stream_delete(state)
    for label, trace in (("C99 output", result), ("Irregular C99 output", irregular),
                         ("Coarse native reference", reference_coarse), ("Refined native reference", reference)):
        require_trace(label, trace)
    difference = float(max(abs(result-reference)))
    refinement = float(max(abs(reference-reference_coarse)))
    edges = edge_metrics(result, fine)
    native_edges = edge_metrics(reference, fine)
    tail = float(max(abs(result[ZERO_START+256:])))
    tests = {"reference_refines": refinement <= LIMITS["refinement_max_v"],
             "sample_error": difference <= LIMITS["stream_error_max_v"],
             "alignment": all(abs(row["half_step_crossing_frames"] - LIMITS["crossing_nominal_frames"])
                              <= LIMITS["crossing_tolerance_frames"] for row in edges),
             "overshoot": all(row["overshoot_fraction"] <= LIMITS["overshoot_fraction_max"] for row in edges),
             "settling": all(row["settling_frames"] < LIMITS["settling_max_frames"] for row in edges),
             "zero_tail": tail <= LIMITS["zero_tail_max_v"],
             "reset_and_irregular_partition": result.tobytes() == irregular.tobytes()}
    return {"scope": "owned_nonperiodic_numeric_edges_only", "samples": len(X),
            "compiled_c_sha256": compiled_hash, "limits": LIMITS, "checks": tests,
            "reference_refinement_max_v": refinement, "sample_error_max_v": difference,
            "zero_tail_max_v": tail, "edges": edges, "reference_edges": native_edges,
            "status": "matched" if all(tests.values()) else "not_matched", "hardware": "not_run"}


if __name__ == "__main__":
    report = check()
    print(json.dumps(report, indent=2))
    raise SystemExit(0 if report["status"] == "matched" else 1)
