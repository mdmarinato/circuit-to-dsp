"""Numerical holdout: distinguish gate-to-output charge from a grounded load."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np

from scripts.check_owned_jfet_attenuator import residual, solve
from scripts.check_owned_jfet_transient import DECK, gate


POINTS_US = np.array([100, 199, 202, 205, 208, 212, 233, 300, 699, 705, 710, 715, 722, 755, 820, 950])
CLOAD, CBRIDGE = 100e-9, 1e-9
V_LIMIT, Q_LIMIT, MUTANT_MIN = 2e-6, 2e-12, 5e-3
RUN = """
from circuit2dsp.spice_runtime import load_spice
from sys import argv
spice = load_spice()
spice.ngSpice_Init(*([None] * 7))
for cmd in ('source ' + argv[1], 'tran 0.1u 1m 0 ' + argv[3],
            'set numdgt=15', 'wrdata ' + argv[2] + ' v(gate) v(out)'):
    if spice.ngSpice_Command(cmd.encode()):
        raise SystemExit(cmd)
"""


def deck_for(vin):
    # Use native C between gate and output, no Python behavior in this deck.
    text = DECK.replace("capacitor response", "gate feedthrough").replace(
        "Vin in 0 DC 0.06", f"Vin in 0 DC {vin}").replace(
        "Cload out 0 100n", "Cload out 0 100n\nCbridge gate out 1n")
    assert "Cbridge gate out 1n" in text
    return text


def trace(deck, step):
    with TemporaryDirectory(prefix="jfet-bridge-") as directory:
        root = Path(directory)
        source, result = root / "probe.cir", root / "probe.tsv"
        source.write_text(deck)
        subprocess.run([sys.executable, "-c", RUN, str(source), str(result), step],
                       check=True, timeout=15)
        t, vg, clock, out = np.loadtxt(result).T
    if (len(t) < 5000 or not np.isfinite([t, vg, clock, out]).all()
            or not np.array_equal(t, clock) or not np.all(np.diff(t) > 0)
            or t[0] > 1e-12 or t[-1] < 999e-6):
        raise ValueError("Incomplete native trace.")
    if max(abs(v - gate(ti)) for v, ti in zip(vg, t)) > 1e-8:
        raise ValueError("Incorrect native gate stimulus.")
    return t, vg, out


def integrate(vin, divisions=20, bridge=True):
    # Integer microsecond boundaries include every gate-slope break.
    # Within each segment RK4 sees the same one-sided slope at both ends.
    v = solve(vin, -1.6)
    dt = 1e-6 / divisions
    vals = {}
    for start, end, slope in ((0, 200, 0), (200, 210, 120000),
                              (210, 700, 0), (700, 720, -60000), (720, 951, 0)):
        forcing = CBRIDGE * slope if bridge else 0.

        def rate(t, voltage):
            return (residual(vin, voltage, gate(t)) + forcing) / (CLOAD + CBRIDGE)

        for tick in range(start * divisions, end * divisions):
            t = tick * dt
            if not tick % divisions:
                vals[tick // divisions] = v
            k1 = rate(t, v)
            k2 = rate(t + dt/2, v + dt*k1/2)
            k3 = rate(t + dt/2, v + dt*k2/2)
            k4 = rate(t + dt, v + dt*k3)
            v += dt * (k1 + 2*k2 + 2*k3 + k4)/6
    return np.array([vals[us] for us in POINTS_US])


def check():
    results = []
    probes = POINTS_US * 1e-6
    for vin in (-0.06, 0.06):
        deck = deck_for(vin)
        t, vg, v = trace(deck, "0.1u")
        coarse_t, _, coarse = trace(deck, "0.2u")
        ref = np.interp(probes, t, v)
        cap_grounded = integrate(vin, bridge=False)  # Preserve total capacitance.
        kcl = []
        for a, b in zip(probes[:-1], probes[1:]):
            knots = np.r_[a, t[(t > a) & (t < b)], b]
            node = np.interp(knots, t, v)
            control = np.interp(knots, t, vg)
            charge = (CLOAD + CBRIDGE) * (node[-1] - node[0]) - CBRIDGE * (control[-1] - control[0])
            current = [residual(vin, vi, gi) for vi, gi in zip(node, control)]
            kcl.append(abs(charge - np.trapezoid(current, knots)))
        prediction = integrate(vin)
        row = {"input_v": vin, "deck_sha256": hashlib.sha256(deck.encode()).hexdigest(),
               "max_error_v": float(max(abs(prediction - ref))),
               "max_kcl_error_c": float(max(kcl)),
               "native_refinement_v": float(max(abs(np.interp(probes, coarse_t, coarse) - ref))),
               "rk4_refinement_v": float(max(abs(prediction - integrate(vin, divisions=40)))),
               "grounded_bridge_error_v": float(max(abs(cap_grounded - ref)))}
        if not (row["max_error_v"] < V_LIMIT and row["max_kcl_error_c"] < Q_LIMIT
                and max(row["native_refinement_v"], row["rk4_refinement_v"]) < V_LIMIT/2
                and row["grounded_bridge_error_v"] > MUTANT_MIN):
            raise ValueError(f"JFET feedthrough holdout did not pass: {row}")
        results.append(row)
    return {"scope": "authored_numeric_external_capacitor_only", "points_per_case": len(probes),
            "cases": results, "hardware": "not_run"}


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
