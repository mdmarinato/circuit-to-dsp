"""Compare a lab-only fixed-step ECL circuit integrator against ngspice."""

import argparse
from hashlib import sha256
import json
from math import exp, expm1, isfinite
import os
from pathlib import Path

import numpy as np

from scripts.check_circuitjs_ecl_tank import SOURCE, SOURCE_SHA256
from scripts.check_circuitjs_relaxation_engine import exact_checkout
from scripts.check_ecl_ngspice_reference import END, SAVED_I, SAVED_V, reference_trace, summarize

RATES = (44100, 48000, 96000)
VOLTAGE_LIMIT = .003
CURRENT_LIMIT = .00012
VT, IS, GMIN = .025865, 1e-13, 1e-12
BF, ALPHA = 100., 1.01


def device_current(voltage):
    return IS * expm1(voltage / VT) + GMIN * voltage


def emitter_voltage(tank):
    # Sum the two emitter currents and the tail resistor current. The
    # residual is monotone, so a bracket protects the Newton solve.
    a, b = -1.5, .5
    emitter = max(tank, 0.) - .58
    reverse = device_current(tank) + device_current(-tank)
    for _ in range(24):
        vbe1, vbe2 = tank - emitter, -emitter
        forward = device_current(vbe1) + device_current(vbe2)
        residual = (emitter + 5.2) / 4700 + reverse - ALPHA * forward
        if abs(residual) < 1e-13:
            return emitter
        if residual > 0:
            b = emitter
        else:
            a = emitter
        derivative = 1 / 4700 + ALPHA * (IS / VT * (exp(vbe1 / VT) + exp(vbe2 / VT)) + 2 * GMIN)
        next_emitter = emitter - residual / derivative
        emitter = next_emitter if a < next_emitter < b else (a + b) / 2
    raise ValueError("Emitter root did not converge within 24 iterations.")


def derivative(tank, current):
    if not isfinite(tank) or not isfinite(current) or abs(tank) > 1.5 or abs(current) > .1:
        raise ValueError("State outside the bounded ECL lab model.")
    emitter = emitter_voltage(tank)
    # Q1 base is at the tank. Q2 collector is at the same tank. BR=1.
    base1 = device_current(tank - emitter) / BF + device_current(tank)
    collector2 = device_current(-emitter) - 2 * device_current(-tank)
    return (-(current + 2 * tank / 4474 + base1 + collector2) / 50e-6, tank / .1)


def advance(tank, current, dt, *, method="rk4"):
    v1, i1 = derivative(tank, current)
    if method == "euler":
        return tank + dt * v1, current + dt * i1
    if method != "rk4":
        raise ValueError("Unknown fixed-step integration method.")
    v2, i2 = derivative(tank + dt * v1 / 2, current + dt * i1 / 2)
    v3, i3 = derivative(tank + dt * v2 / 2, current + dt * i2 / 2)
    v4, i4 = derivative(tank + dt * v3, current + dt * i3)
    return tank + dt * (v1 + 2 * v2 + 2 * v3 + v4) / 6, current + dt * (i1 + 2 * i2 + 2 * i3 + i4) / 6


def trace(rate, stored, method="rk4"):
    count = round(rate * END)
    tank, current = (SAVED_V, SAVED_I) if stored else (0., 0.)
    values = np.empty((count, 3))
    for index in range(count):
        tank, current = advance(tank, current, 1 / rate, method=method)
        values[index] = tank, emitter_voltage(tank), current
    return np.arange(1, count + 1) / rate, values


def resample(reference, t):
    if t[0] < reference[0, 0] or t[-1] > reference[-1, 0] + 1e-13:
        raise ValueError("Reference does not cover the whole candidate grid.")
    return np.array([np.interp(t, reference[:, 0], reference[:, k]) for k in (1, 2, 3)]).T


def edges(t, out):
    hits = np.flatnonzero((out[:-1] < .3) & (out[1:] >= .3))
    return t[hits] + (t[hits + 1] - t[hits]) * (.3 - out[hits]) / (out[hits + 1] - out[hits])


def compare(t, result, reference, rate):
    if (result.shape != reference.shape or result.shape != (len(t), 3)
            or not np.isfinite(result).all() or not np.isfinite(reference).all()
            or not np.allclose(t, np.arange(1, len(t) + 1) / rate, atol=1e-13, rtol=0)):
        raise ValueError("Invalid fixed-step or reference samples.")
    max_v, max_e, max_i = np.max(abs(result - reference), axis=0)
    edge_candidate, edge_ref = edges(t, result[:, 0]), edges(t, reference[:, 0])
    same_count = len(edge_candidate) == len(edge_ref) and len(edge_ref) >= 12
    edge_error = float(np.max(abs(edge_candidate - edge_ref))) if same_count else None
    passed = (max(max_v, max_e) <= VOLTAGE_LIMIT and max_i <= CURRENT_LIMIT
              and same_count and edge_error <= 1 / rate)
    return {"tank_max_v": float(max_v), "emitter_max_v": float(max_e), "inductor_max_a": float(max_i),
            "reference_edges": len(edge_ref), "candidate_edges": len(edge_candidate),
            "max_edge_error_s": edge_error, "passed": bool(passed)}


def run(root, drawing):
    exact_checkout(root, {"PATH": os.environ.get("PATH", os.defpath)})
    raw = drawing.read_bytes()
    if sha256(raw).hexdigest() != SOURCE_SHA256 or (root / SOURCE).read_bytes() != raw:
        raise ValueError("Use the pinned original ECL drawing.")
    cases, controls = {}, {}
    for stored in (True, False):
        coarse, _ = reference_trace(4474, 6.25e-6, stored=stored)
        fine, deck_hash = reference_trace(4474, 3.125e-6, stored=stored)
        raw_reference = {str(step): summarize(raw_trace, step, stored)["trace_sha256"]
                         for raw_trace, step in ((coarse, 6.25e-6), (fine, 3.125e-6))}
        name = "saved" if stored else "zero_storage"
        for rate in RATES:
            t, numeric = trace(rate, stored)
            reference = resample(fine, t)
            key = f"{name}_{rate}"
            cases[key] = {"deck_sha256": deck_hash, "reference_trace_sha256": raw_reference,
                          "reference_refinement": compare(t, resample(coarse, t), reference, rate),
                          "rk4": compare(t, numeric, reference, rate)}
            if rate == 48000:
                _, euler = trace(rate, stored, "euler")
                controls[key] = compare(t, euler, reference, rate)
    passed = (all(v["reference_refinement"]["passed"] and v["rk4"]["passed"] for v in cases.values())
              and all(not v["passed"] for v in controls.values()))
    return {"scope": "fixed-step lab only; no product export or real-time qualification",
            "source_sha256": SOURCE_SHA256,
            "limits": {"voltage_v": VOLTAGE_LIMIT, "current_a": CURRENT_LIMIT, "edge_frames": 1},
            "cases": cases, "euler_controls": controls, "passed": passed}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("circuitjs_root", type=lambda value: Path(value).resolve())
    parser.add_argument("original", type=lambda value: Path(value).resolve())
    args = parser.parse_args()
    receipt = run(args.circuitjs_root, args.original)
    print(json.dumps(receipt, indent=2, allow_nan=False))
    raise SystemExit(not receipt["passed"])


if __name__ == "__main__":
    main()
