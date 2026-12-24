"""Falsification bench: numeric asymmetric clip/recovery, no audio or WDF."""
import argparse
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np

from circuit2dsp.converter import analyze_netlist
from scripts.report_rc_fidelity import render_filter

FS = 48000
PRODUCT = "R1 in out 10k\nD1 out 0 DSI\nD2 0 out DSCHOTTKY\nC1 out 0 47n\n"
NATIVE = """Asymmetric clipping, independent numeric oracle
Vin in 0 {source}
Rfeed in out 10000
Dfwd out 0 SiProbe
Drev 0 out SchProbe
Cmem out 0 47n
.model SiProbe D(IS=1e-12 N=1)
.model SchProbe D(IS=1e-7 N=1.05)
.temp 27
.options tnom=27 reltol=1e-8 abstol=1e-14 vntol=1e-10
.end
"""
ORACLE = """
import sys
from circuit2dsp.spice_runtime import load_spice
lib=load_spice()
lib.ngSpice_Init(*([None]*7))
for cmd in ('source ' + sys.argv[1], 'set numdgt=16', sys.argv[2],
            'wrdata ' + sys.argv[3] + ' v(in) v(out)'):
    if lib.ngSpice_Command(cmd.encode()):
        raise SystemExit(cmd)
"""
EDGES = 48
LIMITS = {
    "dc_error_max_v": .001, "asymmetry_min_v": .020,
    "asymmetry_error_max_v": .005, "recovery_rms_max_v": .001,
    "recovery_peak_max_v": .005, "kcl_max_a": 1e-9,
    "history_difference_min_v": .010, "mutated_recovery_peak_min_v": .010,
}
REFINEMENT_MAX_V = 1e-5  # numerical-control check, independent of product acceptance


def run_native(source, analysis):
    with TemporaryDirectory(prefix="c2d-asym-probe-") as tmp:
        d = Path(tmp)
        path, out = d / "probe.cir", d / "probe.tsv"
        path.write_text(NATIVE.format(source=source))
        subprocess.run([sys.executable, "-c", ORACLE, str(path), analysis, str(out)],
                       check=True, timeout=15)
        array = np.loadtxt(out)
    if array.ndim != 2 or array.shape[1] != 4 or not np.isfinite(array).all():
        raise ValueError("Incomplete ngspice measurements.")
    if not np.array_equal(array[:, 0], array[:, 2]):
        raise ValueError("Different ngspice vector axes.")
    return array[:, (0, 1, 3)].T


def native_dc():
    t, vin, vout = run_native("DC 0", "dc vin -0.8 0.8 1.6")
    if not np.allclose(vin, [-.8, .8], rtol=0, atol=1e-12):
        raise ValueError("Wrong DC stimulus.")
    return vout


def native_transient(level, release, length, subdivision, transition=1e-9):
    start, stop = EDGES / FS, release / FS
    indices = np.arange(length)
    grid = indices / FS
    last = grid[-1]
    points = ((0, 0), (start-transition, 0), (start, level),
              (stop-transition, level), (stop, 0), (last, 0))
    source = "DC 0 PWL(" + " ".join(f"{t:.17g} {x:.17g}" for t, x in points) + ")"
    time, vin, out = run_native(source, f"tran {1/FS:.17g} {last:.17g} 0 {1/(FS*subdivision):.17g}")
    if not np.all(np.diff(time) > 0) or abs(time[0]) >= 1e-12 or time[-1] < last - 1e-12:
        raise ValueError("Wrong transient coverage.")
    expected = np.zeros(length)
    expected[EDGES:release] = level
    if not np.allclose(np.interp(grid, time, vin), expected, rtol=0, atol=1e-5):
        raise ValueError("ngspice did not see the declared samples at the sample times.")
    return np.interp(grid, time, out)


def product_kernel(deck, samples):
    return render_filter(analyze_netlist(deck.encode())["source"], samples)[0]


def kcl(vin, out):
    # Discrete trapezoidal state at the exact emitted samples, checked
    # separately from the continuous native time trace.
    thermal = 8.617333262145e-5 * 300.15
    g = 2 * FS * 47e-9
    diodes = 1e-12 * np.expm1(out / thermal) - 1e-7 * np.expm1(-out / (1.05 * thermal))
    hist, peak = 0., 0.
    for x, v, i in zip(vin, out, diodes):
        peak = max(peak, abs((x-v)/10000 - i - g*v + hist))
        hist = 2*g*v - hist
    return peak


def run(widths=(24, 144)):
    short, long = widths
    decks = {"nominal": PRODUCT, "zero_cap": PRODUCT.replace("C1 out 0 47n\n", ""),
             "extra_cap": PRODUCT.replace("47n", "100n"),
             "symmetric": PRODUCT.replace("DSCHOTTKY", "DSI")}
    dc = native_dc()
    row = {}
    dc_stats = {}
    for key, deck in decks.items():
        settled = [product_kernel(deck, np.r_[0., np.full(4096, x)])[-1] for x in (-.8, .8)]
        dc_stats[key] = {"outputs_v": settled, "error_v": float(max(abs(settled-dc))),
                         "asymmetry_v": float(abs(sum(settled)))}
    for level, width in product((-.8, .8), widths):
        release = EDGES + width
        drive = np.zeros(release + 384)
        drive[EDGES:release] = level
        observed = product_kernel(PRODUCT, drive)
        coarse = native_transient(level, release, len(drive), 16)
        fine = native_transient(level, release, len(drive), 32)
        # Separate secondary diagnostic: continuous linear interpolation
        # between declared samples, not a shift/fitting of the ZOH oracle.
        ramp = native_transient(level, release, len(drive), 32, transition=1/FS)
        recovery = slice(release + 6, release + 31)
        after_edge = slice(release + 1, release + 384)
        diff = observed - fine
        differences = {}
        for key in ("zero_cap", "extra_cap"):
            mutated = product_kernel(decks[key], drive)
            differences[key] = float(max(abs(mutated[recovery] - fine[recovery])))
        row[(level, width)] = {
            "refinement_v": float(max(abs(fine-coarse))),
            "recovery_rms_v": float(np.sqrt(np.mean(diff[recovery]**2))),
            "recovery_peak_v": float(max(abs(diff[recovery]))),
            "post_edge_peak_v": float(max(abs(diff[after_edge]))),
            "at_release_error_v": float(diff[release]),
            "first_post_edge_error_v": float(diff[release+1]),
            "linear_slope_diagnostic_recovery_peak_v": float(max(abs(observed[recovery]-ramp[recovery]))),
            "kcl_a": float(kcl(drive, observed)), "mutant_recovery_peak_v": differences,
            "spice_recovery": fine[recovery],
            "product_end_plateau_v": float(observed[release-1]),
            "spice_end_plateau_v": float(fine[release-1]),
        }
    short_long = {str(level): float(max(abs(row[(level, short)]["spice_recovery"] -
                                            row[(level, long)]["spice_recovery"]))) for level in (-.8, .8)}
    actual_asym = abs(sum(row[(x, long)]["product_end_plateau_v"] for x in (-.8,.8)))
    reference_asym = abs(sum(row[(x, long)]["spice_end_plateau_v"] for x in (-.8,.8)))
    for result in row.values():
        del result["spice_recovery"]
    gates = {
        "reference_refines": all(r["refinement_v"] <= REFINEMENT_MAX_V for r in row.values()),
        "nominal_and_cap_mutants_preserve_dc": all(dc_stats[k]["error_v"] <= LIMITS["dc_error_max_v"]
                                                  for k in ("nominal", "zero_cap", "extra_cap")),
        "native_asymmetry_matches": reference_asym > LIMITS["asymmetry_min_v"]
                                    and abs(actual_asym-reference_asym) <= LIMITS["asymmetry_error_max_v"],
        "symmetry_mutant_detectable": dc_stats["symmetric"]["asymmetry_v"] < .001,
        "history_detectable": max(short_long.values()) >= LIMITS["history_difference_min_v"],
        "cap_mutants_detectable": all(max(r["mutant_recovery_peak_v"][k] for r in row.values())
                                     >= LIMITS["mutated_recovery_peak_min_v"]
                                     for k in ("zero_cap", "extra_cap")),
        "recovery_matches": all(r["recovery_rms_v"] <= LIMITS["recovery_rms_max_v"]
                                and r["recovery_peak_v"] <= LIMITS["recovery_peak_max_v"]
                                for r in row.values()),
        "discrete_kcl_matches": all(r["kcl_a"] <= LIMITS["kcl_max_a"] for r in row.values()),
    }
    return {"status": "matched" if all(gates.values()) else "not_matched",
            "scope": "asymmetric_diode_rc_numeric_only",
            "rate_hz": FS, "limits": LIMITS, "reference_refinement_max_v": REFINEMENT_MAX_V,
            "native_deck_template_sha256": sha256(NATIVE.encode()).hexdigest(),
            "native_dc_v": dc.tolist(), "dc": dc_stats,
            "plateau_asymmetry_v": {"vult": actual_asym, "native": reference_asym},
            "native_short_vs_long_recovery_peak_v": short_long,
            "runs": [{"level_v": key[0], "width_frames": key[1], **result} for key, result in row.items()],
            "gates": gates}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pulse-suite", choices=("original", "duration"), default="original")
    args = parser.parse_args()
    report = run((2, 96) if args.pulse_suite == "duration" else (24, 144))
    print(json.dumps(report, indent=2))
    raise SystemExit(0 if report["status"] == "matched" else 1)
