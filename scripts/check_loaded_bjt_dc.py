"""Compare an authored resistively loaded static NPN stage to ngspice."""

from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from circuit2dsp.spice_runtime import load_spice
from scripts.check_owned_bjt_static import VT

DECK = """Owned loaded NPN DC holdout
Vin in 0 0
Vcc rail 0 5
Rb in b 33k
Rc rail c {load}
Re e 0 470
Q1 c b e test
.model test NPN(IS=8e-15 BF=160 BR=3 NF=1 NR=1 VAF=32 VAR=8)
.temp 27
.options tnom=27 gmin=1e-14 reltol=1e-10 abstol=1e-15 vntol=1e-12
.end
"""
LOADS = (2200, 4700)
GRID = np.arange(49) / 20
WEIGHTS = np.array([33000., 4700., 470.])


def native(load):
    spice = load_spice()
    if spice.ngSpice_Init(*([None] * 7)):
        raise RuntimeError("Could not initialize libngspice.")

    def cmd(command):
        if spice.ngSpice_Command(command.encode()):
            raise RuntimeError(f"Native command failed: {command}")

    with TemporaryDirectory(prefix="c2d-loaded-npn-") as work:
        deck, trace = Path(work) / "probe.cir", Path(work) / "probe.tsv"
        deck.write_text(DECK.format(load=load))
        try:
            cmd(f"source {deck}")
            cmd("set wr_singlescale")
            cmd("set numdgt=16")
            cmd("dc vin 0 2.4 .05")
            cmd(f"wrdata {trace} v(b) v(c) v(e) i(vin) i(vcc)")
            data = np.loadtxt(trace)
        finally:
            cmd("destroy all")
    if (data.shape != (len(GRID), 6) or not np.isfinite(data).all()
            or not np.allclose(data[:, 0], GRID, atol=2e-14, rtol=0)):
        raise ValueError("Native trace did not cover the input grid.")
    return data[:, 1:4], -data[:, 4:6]


def residual(v, drive, load, omit_reverse):
    b, c, e = v
    be, bc = b - e, b - c
    f = 8e-15 * np.expm1(be / VT)
    r = 0. if omit_reverse else 8e-15 * np.expm1(bc / VT)
    transport = (f - r) * (1 - bc / 32 - be / 8)
    ib = f / 160 + r / 3
    ic = transport - r / 3
    return np.array([ib + (b - drive) / 33000,
                     ic + (c - 5) / load,
                     e / 470 - ib - ic])


def independent(load, *, omit_reverse=False):
    def vector(v, drive):
        return WEIGHTS * residual(v, drive, load, omit_reverse)

    v = np.array([0., 5., 0.])
    rows = []
    for drive in GRID:
        for _ in range(80):
            y = vector(v, drive)
            norm = np.linalg.norm(y, ord=np.inf)
            if norm <= 1e-11:
                break
            perturb = np.eye(3) * 1e-6
            jacobian = np.column_stack([
                (vector(v + d, drive) - vector(v - d, drive)) / 2e-6
                for d in perturb
            ])
            increment = np.linalg.solve(jacobian, -y)
            for k in range(24):
                trial = v + increment * 2. ** -k
                if np.linalg.norm(vector(trial, drive), ord=np.inf) < norm:
                    v = trial
                    break
            else:
                raise RuntimeError(f"DC update stalled: {load=} {drive=}")
        else:
            raise RuntimeError(f"DC solve did not converge: {load=} {drive=}")
        rows.append(v.copy())
    return np.asarray(rows)


def run():
    predictions = {load: independent(load) for load in LOADS}
    report = {}
    for load in LOADS:
        measured, supply = native(load)
        claimed = predictions[load]
        expected_supply = np.column_stack(((GRID - claimed[:, 0]) / 33000,
                                           (5 - claimed[:, 1]) / load))
        other = next(candidate for candidate in LOADS if candidate != load)
        item = {
            "peak_node_error_v": np.max(abs(claimed - measured), axis=0).tolist(),
            "peak_supply_error_a": np.max(abs(expected_supply - supply), axis=0).tolist(),
            "max_independent_node_kcl_a": float(max(
                np.max(abs(residual(v, drive, load, False))) for drive, v in zip(GRID, claimed)
            )),
            "low_drive_collector_rail_delta_v": float(abs(measured[0, 1] - 5)),
            "forward_bias_reverse_off_points": int(np.count_nonzero(
                (measured[:, 0] - measured[:, 1] < 0)
                & (measured[:, 0] - measured[:, 2] > .56))),
            "forward_bias_reverse_on_points": int(np.count_nonzero(
                (measured[:, 0] - measured[:, 1] > .35)
                & (measured[:, 0] - measured[:, 2] > .56))),
            "omit_reverse_peak_collector_error_v": float(np.max(
                abs(independent(load, omit_reverse=True)[:, 1] - measured[:, 1]))),
            "swapped_load_peak_collector_error_v": float(np.max(
                abs(predictions[other][:, 1] - measured[:, 1]))),
        }
        if not (max(item["peak_node_error_v"]) < 1e-4
                and max(item["peak_supply_error_a"]) < 5e-8
                and item["max_independent_node_kcl_a"] < 5e-14
                and item["low_drive_collector_rail_delta_v"] < 1e-5
                and item["forward_bias_reverse_off_points"] > 0
                and item["forward_bias_reverse_on_points"] > 0
                and item["omit_reverse_peak_collector_error_v"] > .1
                and item["swapped_load_peak_collector_error_v"] > .1):
            raise ValueError(f"Loaded NPN holdout failed: {load=} {item=}")
        report[str(load)] = item
    return {
        "scope": "authored static topology; not a measured transistor or an audio effect",
        "node_order": ["base", "collector", "emitter"],
        "supply_order": ["drive", "rail"],
        "source_template_sha256": sha256(DECK.encode()).hexdigest(),
        "drive_v": GRID.tolist(),
        "loads_ohms": report,
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, allow_nan=False))
