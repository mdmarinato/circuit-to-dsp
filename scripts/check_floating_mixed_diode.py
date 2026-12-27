"""Check an owned floating nonlinear branch using static voltage probes."""
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from circuit2dsp.converter import analyze_netlist
from circuit2dsp.spice_runtime import load_spice
from scripts.report_rc_fidelity import render_filter

PRODUCT = """R1 in a 2k2
R2 a 0 10k
R3 in out 10k
R4 out 0 2k2
D1 a out DSI
D2 out a DSCHOTTKY
"""
# Separate native deck: absolute conductances and terminals, without copying
# or translating the importer graph. Static ideal diode models, no Cj or BV.
NATIVE = """Owned floating mixed-junction DC reference
Vin in 0 0
Rleft_rail in left 2200
Rleft_return left 0 10000
Rout_rail in out 10000
Rout_return out 0 2200
Dsi left out silicon
Dsch out left schottky
.model silicon D(IS=1e-12 N=1)
.model schottky D(IS=1e-7 N=1.05)
.temp 27
.options tnom=27 reltol=1e-10 abstol=1e-15 vntol=1e-12 gmin=1e-14
.end
"""
DRIVE = np.arange(-18, 19) / 20
THRESHOLDS = {"compiled_error_v": 2e-6, "native_kcl_error_a": 2e-10,
              "wrong_topology_min_peak_v": .01, "order_error_v": 2e-8}


def native():
    lib = load_spice()
    if lib.ngSpice_Init(*([None] * 7)):
        raise RuntimeError("Could not initialize libngspice.")
    with TemporaryDirectory(prefix="c2d-floating-junction-") as tmp:
        root = Path(tmp)
        source, trace = root / "fixture.cir", root / "numeric.tsv"
        source.write_text(NATIVE)

        def command(cmd):
            if lib.ngSpice_Command(cmd.encode()):
                raise RuntimeError(f"Native command failed: {cmd}")

        try:
            command(f"source {source}")
            command("save all @dsi[id] @dsch[id]")
            command("set numdgt=16")
            command("set wr_singlescale")
            command("dc vin -0.9 0.9 0.05")
            command(f"wrdata {trace} v(in) v(left) v(out) @dsi[id] @dsch[id]")
            data = np.loadtxt(trace)
        finally:
            command("destroy all")
    if (data.shape != (len(DRIVE), 6) or not np.isfinite(data).all()
            or not np.allclose(data[:, :2], DRIVE[:, None], rtol=0, atol=1e-13)):
        raise ValueError("Native source did not produce the declared DC grid.")
    _, _, left, out, silicon, schottky = data.T
    return left, out, silicon - schottky


def junction_current(delta):
    thermal = 300.15 * 8.617333262145e-5
    return (1e-12 * np.expm1(delta / thermal)
            - 1e-7 * np.expm1(-delta / (1.05 * thermal)))


def ideal():
    # The two divider Thevenin ports exchange one current with opposite
    # signs. Solve terminal DIFFERENCE, then recover both absolute nodes.
    left_open, out_open = DRIVE * 10000 / 12200, DRIVE * 2200 / 12200
    r_port = 1 / (1 / 2200 + 1 / 10000)
    open_difference = left_open - out_open
    lo = np.minimum(0, open_difference)
    hi = np.maximum(0, open_difference)
    for _ in range(55):
        mid = (lo + hi) / 2
        low = mid + 2 * r_port * junction_current(mid) < open_difference
        lo, hi = np.where(low, mid, lo), np.where(low, hi, mid)
    branch = junction_current((lo + hi) / 2)
    return left_open - r_port * branch, out_open + r_port * branch, branch


def kcl(left, out, branch):
    left_residual = (DRIVE - left) / 2200 - left / 10000 - branch
    out_residual = (DRIVE - out) / 10000 - out / 2200 + branch
    return float(max(np.max(np.abs(left_residual)), np.max(np.abs(out_residual))))

def actual(deck, drive=DRIVE):
    model = analyze_netlist(deck.encode())
    if model["kind"] != "diode_network":
        raise ValueError("Did not use the typed diode-network DSP.")
    return render_filter(model["source"], drive)


def run():
    left, reference, branch = native()
    ideal_left, ideal_out, ideal_branch = ideal()
    observed, hash_js = actual(PRODUCT)
    reversed_grid, _ = actual(PRODUCT, DRIVE[::-1])
    reordered, _ = actual("\n".join(reversed(PRODUCT.splitlines())))
    e_native = kcl(left, reference, branch)
    e_ideal = kcl(ideal_left, ideal_out, ideal_branch)
    e_ideal_compiled = float(np.max(abs(observed - ideal_out)))
    e_compiled = float(np.max(abs(observed - reference)))
    e_order = float(max(np.max(abs(observed - reordered)), np.max(abs(observed - reversed_grid[::-1]))))
    mutations = {
        "reversed_schottky": PRODUCT.replace("D2 out a", "D2 a out"),
        "grounded_branch": PRODUCT.replace("D1 a out", "D1 out 0").replace("D2 out a", "D2 0 out"),
        "omitted_output_load": PRODUCT.replace("R4 out 0 2k2\n", ""),
    }
    bad = {name: float(np.max(abs(actual(deck)[0] - reference))) for name, deck in mutations.items()}
    if (max(e_native, e_ideal) > THRESHOLDS["native_kcl_error_a"]
            or max(e_compiled, e_ideal_compiled) > THRESHOLDS["compiled_error_v"]
            or e_order > THRESHOLDS["order_error_v"] or min(bad.values()) < THRESHOLDS["wrong_topology_min_peak_v"]):
        raise ValueError(f"Floating branch check failed: {e_native=}, {e_ideal=}, {e_compiled=}, {e_ideal_compiled=}, {e_order=}, {bad=}")
    return {
        "scope": "owned electrical DC test; not hardware or an external conversion",
        "samples": len(DRIVE), "range_v": [float(DRIVE[0]), float(DRIVE[-1])],
        "input_sha256": sha256(PRODUCT.encode()).hexdigest(),
        "native_deck_sha256": sha256(NATIVE.encode()).hexdigest(), "kernel_sha256": hash_js,
        "native_kcl_error_a": e_native, "analytic_kcl_error_a": e_ideal,
        "compiled_error_v": e_compiled, "compiled_analytic_error_v": e_ideal_compiled,
        "order_error_v": e_order, "mutation_peak_difference_v": bad, "limits": THRESHOLDS,
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, allow_nan=False))
