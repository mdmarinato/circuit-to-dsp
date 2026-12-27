"""Cross-check the pinned ECL example using an independently wired ngspice deck."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from circuit2dsp.spice_runtime import load_spice
from scripts.check_circuitjs_ecl_tank import bench, LATE

SAVED_V = .5491422454991525
SAVED_I = .004198949591694825
END = .6
MAX_FREQUENCY_DIFFERENCE_HZ = .03
MAX_SPAN_DIFFERENCE_V = .002
MAX_FIRST_CROSSING_DIFFERENCE_S = .00025


def deck(resistance, stored, pin_control):
    cap, ind = (SAVED_V, SAVED_I) if stored else (0, 0)
    # Derive these literal contacts from the drawing, not from simtrace.
    # SPICE Q order is C B E; both emitters share the 4.7 kΩ tail.
    return f"""ECL oscillator independent numeric reference
Vee rail 0 -5.2
Rtail emit rail 4700
Rload out 0 4474
Rtank out 0 {resistance}
Ltank out 0 .1 IC={ind}
Ctank out 0 50u IC={cap}
Q1 0 out emit MOD
Q2 {"0 out" if pin_control else "out 0"} emit MOD
.model MOD NPN (IS=1e-13 BF=100 BR=1 NF=1 NR=1 CJE=0 CJC=0 TF=0 TR=0)
.temp 27
.options TNOM=27 GMIN=1e-12 RELTOL=1e-8 VNTOL=1e-10 ABSTOL=1e-13
.end
"""


def reference_trace(resistance, step, *, stored=True, pin_control=False):
    lib = load_spice()
    if lib.ngSpice_Init(*([None] * 7)):
        raise RuntimeError("Could not start ngspice.")

    def command(line):
        if lib.ngSpice_Command(line.encode()):
            raise RuntimeError(f"ngspice command failed: {line}")

    source = deck(resistance, stored, pin_control)
    with TemporaryDirectory(prefix="ecl-ngspice-") as tmp:
        root = Path(tmp)
        (root / "ecl.cir").write_text(source)
        try:
            command(f"source {root}/ecl.cir")
            command("set numdgt=16")
            command("set wr_singlescale")
            command(f"tran {step} {END} 0 {step} uic")
            command(f"wrdata {root}/probes.txt v(out) v(emit) i(Ltank)")
            trace = np.loadtxt(root / "probes.txt")
        finally:
            command("destroy all")
    return trace, sha256(source.encode()).hexdigest()


def simulate(resistance, step, *, stored=True, pin_control=False):
    trace, source_hash = reference_trace(resistance, step, stored=stored, pin_control=pin_control)
    return {"deck_sha256": source_hash,
            "tank_resistance_ohm": resistance, "max_step_s": step,
            "stored_lc_state": stored, "q2_collector_base_swapped": pin_control,
            **summarize(trace, step, stored)}


def summarize(trace, step, stored):
    if (trace.ndim != 2 or trace.shape[1] != 4 or len(trace) < 2
            or not np.isfinite(trace).all()):
        raise ValueError("Expected finite time, output, emitter and inductor current vectors.")
    t, out, emitter, current = trace.T
    delta_t = np.diff(t)
    cap, ind = (SAVED_V, SAVED_I) if stored else (0., 0.)
    if (not 0 < t[0] <= step or abs(t[-1] - END) > 1e-10 or min(delta_t) <= 0
            or max(delta_t) > step * (1 + 1e-9) or abs(out[0] - cap) > .002
            or abs(current[0] - ind) > 1e-5 or max(emitter) > .05 or min(emitter) < -5.2):
        raise ValueError("Trace grid, pin mapping, or initial storage does not match.")
    late_out = out[t >= LATE]

    def crossings(level):
        ix = np.flatnonzero((out[:-1] < level) & (out[1:] >= level))
        edges = t[ix] + delta_t[ix] * (level - out[ix]) / (out[ix + 1] - out[ix])
        late = edges[edges >= LATE]
        return {"first_rising_s": float(edges[0]) if len(edges) else None, "late_crossings": len(late),
                "late_frequency_hz": float(1 / np.median(np.diff(late))) if len(late) > 1 else None}

    return {"samples": len(t), "trace_sha256": sha256(trace.astype("<f8").tobytes()).hexdigest(),
            "late_peak_to_peak_v": float(np.ptp(late_out)), "strong_crossings": crossings(.3),
            "zero_crossings": crossings(0.)}


def compare(strong, reference):
    x, y = strong["strong_crossings"], reference["strong_crossings"]
    if min(x["late_crossings"], y["late_crossings"]) < 12:
        raise ValueError("Too few sustained crossings for a comparison.")
    error = {
        "late_frequency_hz": abs(x["late_frequency_hz"] - y["late_frequency_hz"]),
        "late_span_v": abs(strong["late_peak_to_peak_v"] - reference["late_peak_to_peak_v"]),
        "first_crossing_s": abs(x["first_rising_s"] - y["first_rising_s"]),
    }
    limits = (MAX_FREQUENCY_DIFFERENCE_HZ, MAX_SPAN_DIFFERENCE_V, MAX_FIRST_CROSSING_DIFFERENCE_S)
    if not all(math_value < limit for math_value, limit in zip(error.values(), limits)):
        raise ValueError(f"The independent comparison exceeded a bound: {error}")
    return error


def check_controls(cases):
    weak = cases["damped"]
    swapped = cases["wrong_q2_pins"]
    if (weak["strong_crossings"]["first_rising_s"] is not None or weak["late_peak_to_peak_v"] >= .005
            or weak["zero_crossings"]["late_crossings"] < 12 or swapped["strong_crossings"]["late_crossings"]
            or swapped["zero_crossings"]["late_crossings"] < 12 or swapped["late_peak_to_peak_v"] >= .3):
        raise ValueError("Controls did not distinguish weak ringing from a sustained output.")


def run(root, path):
    upstream = bench(root, path)
    spice = {"saved": simulate(4474, 25e-6), "saved_fine": simulate(4474, 12.5e-6),
             "zero_storage": simulate(4474, 25e-6, stored=False),
             "damped": simulate(100, 25e-6), "wrong_q2_pins": simulate(4474, 25e-6, pin_control=True)}
    errors = {f"ngspice_{case}_vs_circuitjs_{ref}": compare(spice[case], upstream["cases"][ref])
              for case, ref in (("saved", "original"), ("saved_fine", "half_step"), ("zero_storage", "reset"))}
    errors["ngspice_step_refinement"] = compare(spice["saved"], spice["saved_fine"])
    check_controls(spice)
    return {"scope": "numeric comparison of two simulator models; not DSP export or physical validation",
            "circuitjs": upstream, "ngspice": spice, "absolute_errors": errors}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("circuitjs_root", type=lambda value: Path(value).resolve())
    parser.add_argument("original", type=lambda value: Path(value).resolve())
    args = parser.parse_args()
    print(json.dumps(run(args.circuitjs_root, args.original), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
