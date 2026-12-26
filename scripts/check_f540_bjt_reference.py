"""Read pinned F540 voltages and quantify supply ambiguity without fitting a device."""

import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

import numpy as np

REVISION = "807bf4fea739b19c90d573e3e3351e986988d64a"
CURVES = ("dados_Vce_Vcc_15p5.csv",
          "fc736b7a12c8714e740ebe3edd056a24625f591408616c7e8ba9f01b7640b154")
RAMP = ("dados_Ic_vs_Ib_Vbb_Vcc_15p5V.csv",
        "f510f8383a3d25823c548ce7b9f26fe4ff8a4ac106e60262ae624b1b5a0b7eae")


def load(root, identity, shape):
    name, digest = identity
    raw = (root / name).read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Original capture hash mismatch: {name}")
    table = np.loadtxt(BytesIO(raw), delimiter=",", skiprows=1)
    if table.shape != shape or not np.isfinite(table).all():
        raise ValueError(f"Original capture schema mismatch: {name}")
    return table


def held_out_line(vce, ic):
    # Keep the chosen high-voltage region away from the saturation knee.
    rows = np.flatnonzero(vce >= 2.)
    if len(rows) < 6:
        raise ValueError("Not enough high-voltage rows for alternating holdout.")
    train, holdout = rows[::2], rows[1::2]
    slope, intercept = np.polyfit(vce[train], ic[train], 1)
    linear_error = np.max(abs(ic[holdout] - (slope * vce[holdout] + intercept)))
    flat_error = np.max(abs(ic[holdout] - np.mean(ic[train])))
    return {
        "fit_rows": len(train), "holdout_rows": len(holdout),
        "apparent_early_v": float(intercept / slope) if slope > 0 else None,
        "peak_holdout_linear_a": float(linear_error),
        "peak_holdout_flat_a": float(flat_error),
    }


def run(root):
    curves = load(root, CURVES, (35, 5))
    ramp = load(root, RAMP, (2500, 4))
    rc = curves[:, 0]
    if not np.array_equal(rc, np.arange(100, 3501, 100)):
        raise ValueError("Unexpected decade-resistance ordering.")
    dt = np.diff(ramp[:, 0])
    if not np.allclose(dt, .0004, atol=1e-13, rtol=0):
        raise ValueError("Unexpected ramp sample spacing.")
    comparison = {}
    for supply in (15., 15.5):
        comparison[str(supply)] = {
            str(label): held_out_line(vce, (supply - vce) / rc)
            for label, vce in zip((10000, 12000, 15000, 20000), curves[:, 1:].T)
        }
    return {
        "scope": "measured node voltages; conditional current inference, not model qualification",
        "revision": REVISION,
        "source_sha256": dict((CURVES, RAMP)),
        "collector_curve_rows": len(curves),
        "collector_voltage_points": curves[:, 1:].size,
        "peak_supply_assumption_effect_a": float(max(.5 / rc)),
        "separate_ramp_rows": len(ramp),
        "separate_ramp_period_s": .0004,
        "separate_ramp_vce_min_max_v": [float(np.min(ramp[:, 3])), float(np.max(ramp[:, 3]))],
        "separate_ramp_rows_vbb_below_vbe": int(np.count_nonzero(ramp[:, 1] < ramp[:, 2])),
        "conditional_load_line_fits": comparison,
        "qualification": "blocked: confirm as-measured rail and resistances, base bias and identity",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data_directory", type=Path)
    print(json.dumps(run(parser.parse_args().data_directory), indent=2, allow_nan=False))
