"""Distinguish a settled AC current probe from a railed detector input."""
import argparse
import ctypes as c
from hashlib import sha256
import json
import math
from pathlib import Path

import numpy as np

from circuit2dsp.spice_runtime import load_spice
from scripts.check_factory_compressor import Vec
from scripts.check_that4301_rms_reference import ARCHIVE_SHA256, MODEL_SHA256, pinned_model

STOP = 4.
WINDOWS = (3.45, 3.90)
PROFILES = {"high": 1., "low": .1}
MAX_PIN_V = .10
MAX_DRIFT_V = .00075


def summarize(profiles):
    """Treat drive, virtual ground, settle, and detector scale as separate gates."""
    high, low = (profiles[k] for k in PROFILES)
    late_high, late_low = high[-1], low[-1]
    for entry in (*high, *low):
        if (not all(map(math.isfinite, entry.values())) or entry["current_rms_a"] <= 0
                or entry["pin_min_v"] > entry["pin_max_v"]):
            raise ValueError("Invalid measured voltage or current in detector window.")
    current_ratio = late_high["current_rms_a"] / late_low["current_rms_a"]
    current_step_db = 20 * math.log10(current_ratio)
    if not 19 < current_step_db < 21:
        raise ValueError("The independently measured current step is not close to 20 dB.")
    observed = 1000 * (late_high["detector_v"] - late_low["detector_v"]) / current_step_db
    peak = max(max(abs(q["pin_min_v"]), abs(q["pin_max_v"])) for q in (late_high, late_low))
    drift = max(abs(q[0]["detector_v"] - q[-1]["detector_v"]) for q in (high, low))
    passed = {
        "input_current_ratio": True, "input_near_virtual_ground": peak <= MAX_PIN_V,
        "detector_settled": drift <= MAX_DRIFT_V, "detector_scale": 5.5 < observed < 7,
    }
    return {
        "observed_current_step_db": current_step_db, "detector_scale_mv_per_db": observed,
        "late_peak_input_pin_v": peak, "max_detector_plateau_drift_v": drift,
        "checks_passed": passed, "all_checks_passed": all(passed.values()),
    }


def simulate(model, temperature_c, max_step, *, seed=False):
    if sha256(model).hexdigest() != MODEL_SHA256:
        raise ValueError("The 4301 macro digest does not match the pinned revision.")
    if seed not in (False, True, "input", "ct"):
        raise ValueError("Unsupported operating-point hint.")
    lib = load_spice()
    assert lib.ngSpice_Init(*([None] * 7)) == 0
    lib.ngGet_Vec_Info.argtypes = [c.c_char_p]
    lib.ngGet_Vec_Info.restype = c.POINTER(Vec)
    lib.ngSpice_Circ.argtypes = [c.POINTER(c.c_char_p)]
    rows = [b"THAT 4301 RMS input bias numerical probe", *model.splitlines(),
            b"Vpos vp 0 15", b"Vneg vn 0 -15"]
    for name, amplitude in PROFILES.items():
        rows.extend(line.encode() for line in (
            f"V{name} source{name} 0 SIN(0 {amplitude} 1000)",
            f"Cinput{name} source{name} ac{name} 47u",
            f"Rinput{name} ac{name} probe{name} 10k",
            f"Vsense{name} probe{name} rms{name} 0",
            f"Rtim{name} it{name} vn 2meg",
            f"Ctim{name} ct{name} 0 10u",
            f"X{name} rms{name} it{name} ct{name} out{name} vn vp 0 4301RMS",
        ))
        hint = {True: f"v(rms{name})=0 v(ct{name})=.7",
                "input": f"v(rms{name})=0", "ct": f"v(ct{name})=.7"}.get(seed)
        if hint:
            rows.append(f".nodeset {hint}".encode())
    rows.extend((
        f".temp {temperature_c}".encode(), b".options reltol=1e-6",
        f".tran {max_step} {STOP} 3.4 {max_step}".encode(), b".end",
    ))
    assert lib.ngSpice_Circ((c.c_char_p * (len(rows) + 1))(*rows, None)) == 0
    try:
        assert lib.ngSpice_Command(b"run") == 0

        def vec(name):
            ptr = lib.ngGet_Vec_Info(name.encode())
            assert ptr and ptr.contents.real
            value = ptr.contents
            result = np.ctypeslib.as_array(value.real, shape=(value.length,)).copy()
            assert np.isfinite(result).all()
            return result

        t = vec("time")
        assert len(t) > 10_000 and t[0] <= WINDOWS[0] and abs(t[-1] - STOP) < 1e-9
        assert 0 < np.min(np.diff(t)) and np.max(np.diff(t)) <= max_step * 1.000000001
        windows = {}
        for name in PROFILES:
            detector, drive, pin = (vec(key) for key in (
                f"out{name}", f"i(vsense{name})", f"rms{name}"))
            assert all(q.shape == t.shape for q in (detector, drive, pin))
            windows[name] = []
            for begin in WINDOWS:
                points = begin + (np.arange(5000) + .5) / 100000
                v, i, p = (np.interp(points, t, q) for q in (detector, drive, pin))
                actual = pin[(t >= begin) & (t < begin + .05)]
                assert len(actual) > 100
                windows[name].append({
                    "t_s": begin, "detector_v": float(np.mean(v)),
                    "current_rms_a": float(np.sqrt(np.mean(i * i))),
                    "current_dc_a": float(np.mean(i)),
                    "pin_min_v": float(min(np.min(p), np.min(actual))),
                    "pin_max_v": float(max(np.max(p), np.max(actual))),
                })
        return {"temperature_c": temperature_c, "step_s": max_step, "seeded": seed,
                "windows": windows, **summarize(windows)}
    finally:
        assert lib.ngSpice_Command(b"destroy all") == 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original_zip", type=Path)
    parser.add_argument("--isolate-nodeset", action="store_true",
                        help="Run the two single-node initialization controls at 55 °C.")
    args = parser.parse_args()
    model = pinned_model(args.original_zip)
    cases_to_run = (
        ("nominal", 27, 15e-6, False),
        ("hot_unseeded", 55, 15e-6, False),
        ("hot_refined", 55, 7.5e-6, False),
        ("hot_nodeset", 55, 15e-6, True),
    ) if not args.isolate_nodeset else (
        ("hot_input_hint_only", 55, 15e-6, "input"),
        ("hot_ct_hint_only", 55, 15e-6, "ct"),
    )
    cases = {label: simulate(model, temp, step, seed=seed)
             for label, temp, step, seed in cases_to_run}
    print(json.dumps({
        "scope": "AC-coupled RMS subcircuit diagnostic, not the physical chip or whole compressor",
        "vendor_archive_sha256": ARCHIVE_SHA256, "model_sha256": MODEL_SHA256,
        "cases": cases,
    }, indent=2))


if __name__ == "__main__":
    main()
