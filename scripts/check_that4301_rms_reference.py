"""Probe the unmodified vendor RMS macro with period-averaged numeric traces."""
import argparse
import ctypes as c
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np

from circuit2dsp.spice_runtime import load_spice
from scripts.check_factory_compressor import Vec

ARCHIVE_SHA256 = "a5699cf253cbe2b063a03b2dd8cc2927fe1ab03903ed2f1bb9ae23a0e867733b"
MODEL_SHA256 = "3fc8e958934e874a6dcc1edc2d54b5bd8bb2075cd0903d64dbfd26b4c4fe9b70"
MODEL_NAME = "4301_Macro_01.lib"
RELEASE = .35
ATTACK = 1.25
END = 1.5


def pinned_model(archive):
    """Only the known, byte-exact manufacturer package is executable."""
    with archive.open("rb") as stream:
        raw = stream.read(1_000_001)
    if len(raw) > 1_000_000 or sha256(raw).hexdigest() != ARCHIVE_SHA256:
        raise ValueError("Use the exact pinned THAT Macro Models Revision 05 ZIP.")
    with ZipFile(BytesIO(raw)) as package:
        model = package.read(MODEL_NAME)
    if sha256(model).hexdigest() != MODEL_SHA256:
        raise ValueError("The 4301 macro digest does not match the pinned revision.")
    return model


def simulate(model, capacitance_uf, max_step, *, temperature_c=27):
    if sha256(model).hexdigest() != MODEL_SHA256:
        raise ValueError("The 4301 macro digest does not match the pinned revision.")
    lib = load_spice()
    assert lib.ngSpice_Init(*([None] * 7)) == 0
    lib.ngGet_Vec_Info.argtypes = [c.c_char_p]
    lib.ngGet_Vec_Info.restype = c.POINTER(Vec)
    lib.ngSpice_Circ.argtypes = [c.POINTER(c.c_char_p)]
    rows = [
        b"THAT 4301 RMS numeric probe", *model.splitlines(),
        b"Vpos vp 0 15", b"Vneg vn 0 -15", b"Rtim it vn 2meg",
        f"Ctim ct 0 {capacitance_uf}u".encode(),
        b"Vosc osc 0 SIN(0 1 1000)",
        b"Vamp amp 0 PWL(0 1 0.349999 1 .35 .1 .799999 .1 .8 .01 1.249999 .01 1.25 1)",
        # Inject a zero-mean input current; this is not the DN115 input stage.
        b"Bdrive 0 rms I=.0001*V(osc)*V(amp)",
        b"Xrms rms it ct out vn vp 0 4301RMS", b"Rload out 0 100k",
        b".options reltol=1e-6", f".temp {temperature_c}".encode(),
        f".tran {max_step} {END} 0 {max_step}".encode(), b".end",
    ]
    assert lib.ngSpice_Circ((c.c_char_p * (len(rows) + 1))(*rows, None)) == 0
    try:
        assert lib.ngSpice_Command(b"run") == 0

        def vector(name):
            pointer = lib.ngGet_Vec_Info(name)
            assert pointer and pointer.contents.real
            value = pointer.contents
            return np.ctypeslib.as_array(value.real, shape=(value.length,)).copy()

        t, v = vector(b"time"), vector(b"out")
        assert t.shape == v.shape and len(t) > 10000
        assert t[0] == 0 and abs(t[-1] - END) < 1e-10
        assert np.isfinite(t).all() and np.isfinite(v).all()
        assert np.min(np.diff(t)) > 0 and np.max(np.diff(t)) <= max_step * 1.000000001

        # Average over whole 1 kHz periods rather than fitting carrier ripple.
        period_start = np.arange(round(END * 1000)) / 1000
        probes = period_start[:, None] + (np.arange(128) + .5) / 128000
        mean = np.interp(probes, t, v).mean(axis=1)
        return period_start + .0005, mean
    finally:
        assert lib.ngSpice_Command(b"destroy all") == 0


def mean_window(t, v, a, b):
    points = v[(t >= a) & (t < b)]
    if not len(points) or not np.isfinite(points).all():
        raise ValueError("Invalid trace window.")
    return float(np.mean(points))


def transition(t, v, start, end, before, after):
    """Interpolate a 50% voltage crossing between adjacent cycle means."""
    target = (before + after) / 2
    direction = np.sign(after - before)
    crossing = np.flatnonzero(
        (t[1:] >= start) & (t[:-1] < end)
        & (direction * (v[:-1] - target) < 0)
        & (direction * (v[1:] - target) >= 0))
    if direction == 0 or len(crossing) != 1:
        raise ValueError("Expected exactly one transition at the selected level.")
    i = int(crossing[0])
    return float(t[i] + (t[i+1] - t[i]) * (target - v[i]) / (v[i+1] - v[i]) - start)


def metrics(t, v):
    high = mean_window(t, v, .27, .31)
    mid = mean_window(t, v, .74, .79)
    low = mean_window(t, v, 1.18, 1.24)
    attack_high = mean_window(t, v, 1.44, 1.49)
    return {
        "plateau_v": [high, mid, low],
        "observed_mv_per_db": [(high - mid) * 50, (mid - low) * 50],
        "release_midpoint_s": transition(t, v, RELEASE, .79, high, mid),
        "attack_midpoint_s": transition(t, v, ATTACK, 1.49, low, attack_high),
    }


def temperature_contrast(model):
    """Diagnostic probe; report (do not waive) failures of detector scaling."""
    cases = {}
    for temperature, steps in ((27, (8e-6,)), (55, (8e-6, 4e-6))):
        for step in steps:
            result = metrics(*simulate(model, 10, step, temperature_c=temperature))
            scale_ok = all(5.5 < value < 7 for value in result["observed_mv_per_db"])
            cases[f"{temperature}C_{step:g}s"] = {
                "temperature_c": temperature, "max_step_s": step,
                **result, "detector_scale_gate_passed": scale_ok,
            }
    return {
        "scope": "detector-only temperature diagnostic at the same authored current drive and termination",
        "vendor_archive_sha256": ARCHIVE_SHA256, "model_sha256": MODEL_SHA256,
        "datasheet_typical_mv_per_db": 6.5, "cases": cases,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original_zip", type=Path)
    parser.add_argument("--compare-temperature", action="store_true",
                        help="Check detector scale at 27 and 55 °C, retaining failures in the report.")
    args = parser.parse_args()
    model = pinned_model(args.original_zip)
    if args.compare_temperature:
        print(json.dumps(temperature_contrast(model), indent=2))
        return
    series = {}
    for label, cap, step in (("nominal", 10, 8e-6), ("refined", 10, 4e-6),
                             ("doubled_timing_capacitor", 20, 8e-6), ("zero_capacitance_control", 0, 8e-6)):
        case = metrics(*simulate(model, cap, step))
        series[label] = {"capacitance_uf": cap, "max_step_s": step, **case}
    a, b, doubled, absent = (series[name] for name in series)
    error = max(abs(x-y) for x, y in zip(a["plateau_v"], b["plateau_v"], strict=True))
    assert error < .001
    assert abs(a["release_midpoint_s"] - b["release_midpoint_s"]) < .001
    assert abs(a["attack_midpoint_s"] - b["attack_midpoint_s"]) < .001
    assert all(5.5 < d < 6.5 for d in b["observed_mv_per_db"]), b
    change = doubled["release_midpoint_s"] / b["release_midpoint_s"]
    assert 1.7 < change < 2.2, change
    assert abs(absent["release_midpoint_s"]) < .002
    assert 0 < b["attack_midpoint_s"] < b["release_midpoint_s"] / 10
    print(json.dumps({
        "scope": "pinned vendor detector under an authored current probe; no VCA, compressor, or hardware",
        "vendor_archive_sha256": ARCHIVE_SHA256, "model_sha256": MODEL_SHA256,
        "cases": series, "max_plateau_refinement_delta_v": error,
        "release_midpoint_ratio_double_ct": change, "datasheet_typical_mv_per_db": 6.5,
    }, indent=2))


if __name__ == "__main__":
    main()
