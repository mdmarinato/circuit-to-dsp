"""Validate the incremental gain of an owned two-junction ladder with DC probes."""

from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from circuit2dsp.converter import analyze_netlist
from circuit2dsp.spice_runtime import load_spice
from scripts.report_rc_fidelity import render_filter

PRODUCT = """R1 in a 1k5
R2 a out 3k3
R3 out 0 22k
D1 a 0 DSI
D2 0 out DSCHOTTKY
"""
NATIVE = """Independent incremental-gain ladder
Vin excite 0 DC {bias} AC 1
Rsource excite first 1500
Rlink first output 3300
Rload output 0 22000
Dpositive first 0 native_si
Dnegative 0 output native_sch
.model native_si D(IS=1e-12 N=1)
.model native_sch D(IS=1e-7 N=1.05)
.temp 27
.options tnom=27 gmin=1e-14 reltol=1e-10 abstol=1e-15 vntol=1e-12
.end
"""
BIASES = np.array([-.9, -.55, -.28, -.12, 0., .22, .5, .75, .9])
DELTA = 1e-4
LIMITS = {"gain_abs_v_per_v": 2e-5, "half_step_gain_change_v_per_v": 2e-5,
          "bias_abs_v": 2e-6, "independent_linearization_abs_v_per_v": 2e-6,
          "negative_control_min_peak_v_per_v": .015}


def native():
    lib = load_spice()
    if lib.ngSpice_Init(*([None] * 7)):
        raise RuntimeError("Could not initialize libngspice.")

    def command(value):
        if lib.ngSpice_Command(value.encode()):
            raise RuntimeError(f"Native command failed: {value}")

    with TemporaryDirectory(prefix="c2d-diode-bias-") as tmp:
        path = Path(tmp)
        deck = path / "reference.cir"
        rows = []
        for bias in BIASES:
            op, ac = path / "op.tsv", path / "ac.tsv"
            op.unlink(missing_ok=True)
            ac.unlink(missing_ok=True)
            deck.write_text(NATIVE.format(bias=bias))
            try:
                command(f"source {deck}")
                command("set numdgt=16")
                command("set wr_singlescale")
                command("op")
                command(f"wrdata {op} v(excite) v(first) v(output)")
                command("ac lin 1 1 1")
                command(f"wrdata {ac} v(output)")
                dc, linear = np.loadtxt(op), np.loadtxt(ac)
            finally:
                command("destroy all")
            if (dc.shape != (4,) or linear.shape != (3,) or not np.isfinite(dc).all()
                    or not np.isfinite(linear).all() or abs(dc[1] - bias) > 1e-13
                    or linear[0] != 1 or abs(linear[2]) > 1e-14):
                raise ValueError("Native response did not match the declared DC/linearization probes.")
            rows.append((dc[2], dc[3], linear[1]))
    return np.asarray(rows).T


def analytic_gain():
    # Solve the ideal branch equations separately from the native simulator.
    # For each trial upstream voltage, solve the output-node KCL, then
    # close upstream KCL. The gain is the derivative of this two-node system.
    vt = 300.15 * 8.617333262145e-5
    gs, glink, gload = 1 / 1500, 1 / 3300, 1 / 22000
    def downstream(first):
        low = np.minimum(first, 0)
        high = np.maximum(first, 0)
        for _ in range(55):
            mid = (low + high) / 2
            residual = (glink + gload) * mid - glink * first - 1e-7 * np.expm1(-mid / (1.05 * vt))
            low, high = np.where(residual < 0, mid, low), np.where(residual < 0, high, mid)
        return (low + high) / 2

    low, high = np.minimum(BIASES, 0), np.maximum(BIASES, 0)
    for _ in range(55):
        first = (low + high) / 2
        residual = gs * (first - BIASES) + glink * (first - downstream(first)) + 1e-12 * np.expm1(first / vt)
        low, high = np.where(residual < 0, first, low), np.where(residual < 0, high, first)
    first = (low + high) / 2
    output = downstream(first)
    gs_branch = 1e-12 / vt * np.exp(first / vt)
    gn_branch = 1e-7 / (1.05 * vt) * np.exp(-output / (1.05 * vt))
    a11 = gs + glink + gs_branch
    a22 = glink + gload + gn_branch
    return gs * glink / (a11 * a22 - glink ** 2)


def product(deck):
    analyzed = analyze_netlist(deck.encode())
    if analyzed["kind"] != "diode_network":
        raise ValueError("Expected the diode-network conversion profile.")
    probes = (BIASES[:, None] + DELTA * np.array([-1, -.5, 0, .5, 1])).ravel()
    values, compiler = render_filter(analyzed["source"], probes)
    columns = values.reshape(-1, 5)
    return (columns[:, 2], (columns[:, 4] - columns[:, 0]) / (2 * DELTA),
            (columns[:, 3] - columns[:, 1]) / DELTA, compiler)


def peak(actual, target):
    return float(np.max(abs(actual - target)))


def run():
    _, reference_out, reference_gain = native()
    ideal_gain = analytic_gain()
    model_out, large_probe, product_gain, js = product(PRODUCT)
    positive = {
        "gain_abs_v_per_v": peak(product_gain, reference_gain),
        "half_step_gain_change_v_per_v": peak(product_gain, large_probe),
        "bias_abs_v": peak(model_out, reference_out),
        "independent_linearization_abs_v_per_v": peak(ideal_gain, product_gain),
    }
    wrong = {
        "wrong_shunt_polarity": PRODUCT.replace("D2 0 out", "D2 out 0"),
        "10x_link_resistance": PRODUCT.replace("3k3", "33k"),
        "second_shunt_removed": PRODUCT.replace("D2 0 out DSCHOTTKY\n", ""),
    }
    negative = {name: peak(product(deck)[2], reference_gain) for name, deck in wrong.items()}
    if any(value > LIMITS[name] for name, value in positive.items()) or (
        min(negative.values()) < LIMITS["negative_control_min_peak_v_per_v"]
    ):
        raise ValueError(f"Incremental gain bounds not met: {positive=}, {negative=}")
    return {
        "scope": "static owned ladder; not transient, hardware or external conversion evidence",
        "source_sha256": sha256(PRODUCT.encode()).hexdigest(),
        "reference_template_sha256": sha256(NATIVE.encode()).hexdigest(),
        "vult_js_sha256": js, "bias_v": BIASES.tolist(),
        "native_op_v": reference_out.tolist(),
        "native_gain_v_per_v": reference_gain.tolist(),
        "compiled_gain_v_per_v": product_gain.tolist(),
        "analytic_gain_v_per_v": ideal_gain.tolist(),
        "native_vs_ideal_gain_v_per_v": peak(reference_gain, ideal_gain),
        "limits": LIMITS, "observed": positive, "negative_control_peak_v_per_v": negative,
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, allow_nan=False))
