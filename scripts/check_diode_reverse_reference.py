"""Explain the prior ideal/native ladder difference with no-fit device probes."""

from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from circuit2dsp.spice_runtime import load_spice
from scripts.check_diode_bias_incremental import BIASES, native, peak

VT = 300.15 * 8.617333262145e-5
GMIN = 1e-14
PROBE = """Owned diode reverse-branch holdout
Vin anode 0 {bias:.17g}
Dprobe anode 0 lab
.model lab D(IS=1e-7 N=1.05)
.temp 27
.options tnom=27 gmin=1e-14 reltol=1e-10 abstol=1e-15 vntol=1e-12
.end
"""
# Straddle the calculated transition and include the prior disputed load region.
VOLTAGES = np.r_[-np.array([12., 9., 8., 6.2, 4.6, 3.35, 3.05, 2.95, 2.65, 1.2])
                * VT * 1.05, -.180201]


def law(voltage, saturation, emission, *, reverse_branch):
    scaled = voltage / (VT * emission)
    current = saturation * np.expm1(scaled)
    conductance = saturation * np.exp(scaled) / (VT * emission)
    if reverse_branch:
        # Far enough below zero, the SPICE3 diode model uses a cubic
        # reciprocal correction, joined continuously at scaled voltage -3.
        reverse = scaled < -3
        t = -scaled[reverse]
        correction = (3 / (np.e * t)) ** 3
        current[reverse] = saturation * (correction - 1)
        conductance[reverse] = saturation * 3 * correction / (VT * emission * t)
    return current + GMIN * voltage, conductance + GMIN


def native_device():
    lib = load_spice()
    if lib.ngSpice_Init(*([None] * 7)):
        raise RuntimeError("Could not initialize libngspice.")

    def command(value):
        if lib.ngSpice_Command(value.encode()):
            raise RuntimeError(f"Native command failed: {value}")

    data = []
    with TemporaryDirectory(prefix="c2d-reverse-") as directory:
        root = Path(directory)
        circuit, output = root / "probe.cir", root / "op.tsv"
        for bias in VOLTAGES:
            output.unlink(missing_ok=True)
            circuit.write_text(PROBE.format(bias=bias))
            try:
                command(f"source {circuit}")
                command("save all @dprobe[id] @dprobe[gd]")
                command("op")
                command("set wr_singlescale")
                command("set numdgt=16")
                command(f"wrdata {output} v(anode) @dprobe[id] @dprobe[gd]")
                row = np.loadtxt(output)
            finally:
                command("destroy all")
            if row.shape != (4,) or not np.isfinite(row).all() or abs(row[1] - bias) > 1e-13:
                raise ValueError("Native probe did not produce the commanded voltage.")
            data.append(row[2:])
    return np.asarray(data).T


def gain_at_native_bias(first, output, *, reverse_branch):
    first_g = law(first, 1e-12, 1., reverse_branch=reverse_branch)[1]
    out_g = law(-output, 1e-7, 1.05, reverse_branch=reverse_branch)[1]
    source, link, load = 1 / 1500, 1 / 3300, 1 / 22000
    return source * link / ((source + link + first_g) * (link + load + out_g) - link ** 2)


def run():
    current, conductance = native_device()
    estimate = law(VOLTAGES, 1e-7, 1.05, reverse_branch=True)
    ideal = law(VOLTAGES, 1e-7, 1.05, reverse_branch=False)
    first, output, reference_gain = native()
    native_law_gain = gain_at_native_bias(first, output, reverse_branch=True)
    ideal_at_native_gain = gain_at_native_bias(first, output, reverse_branch=False)
    i = BIASES.tolist().index(.22)
    values = {
        "peak_device_current_a": peak(current, estimate[0]),
        "peak_device_conductance_s": peak(conductance, estimate[1]),
        "ideal_only_peak_conductance_error_s": peak(conductance, ideal[1]),
        "ladder_global_gain_error_v_per_v": peak(native_law_gain, reference_gain),
        "prior_point_ideal_gain_error_v_per_v": abs(ideal_at_native_gain[i] - reference_gain[i]),
        "prior_point_piecewise_gain_error_v_per_v": abs(native_law_gain[i] - reference_gain[i]),
    }
    if not (values["peak_device_current_a"] < 1e-12
            and values["peak_device_conductance_s"] < 1e-11
            and values["ideal_only_peak_conductance_error_s"] > 5e-9
            and values["ladder_global_gain_error_v_per_v"] < 2e-6
            and values["prior_point_ideal_gain_error_v_per_v"] > 5e-6
            and values["prior_point_piecewise_gain_error_v_per_v"] < 1e-8):
        raise ValueError(f"Reverse-branch attribution not supported: {values}")
    return {
        "scope": "explain native device model behavior, not endorse either law in hardware",
        "probe_template_sha256": sha256(PROBE.encode()).hexdigest(),
        "voltages_v": VOLTAGES.tolist(),
        "native_current_a": current.tolist(), "native_conductance_s": conductance.tolist(),
        "ladder_bias_v": BIASES.tolist(), "observed": values,
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, allow_nan=False))
