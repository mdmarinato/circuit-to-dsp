"""Independent translated-model synthetic steady-state capture rehearsal.

Never generates an operator-declared physical receipt. The synthetic output
is a steady-state ngspice AC phasor reconstruction, not an actual transient
capture, and the numeric bounds here are diagnostic only.
"""
import argparse
from decimal import Decimal, localcontext
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.check_len_attenuverter_host import (source_review, audit, model_bytes,
    TL074_SHA, translate_linear_poly, vendor_deck, ac_responses)
from scripts.scoped_capture_attenuverter import (identity_bytes, predict, RAIL, MASK,
    FRACTIONS, LATENCY, INPUT_HEADER, OUTPUT_HEADER)
from scripts.scoped_capture_trace import parse_trace, validate_shared_grid, RATE
from scripts.scoped_capture_score import score_window, ScoreWindow

TONES = ((730, 4320), (1310, 6510))
AMPS = (.01, .006)
PHASES = (.17, -.43)
SETTLE = 48000
WINDOW = 4800
TRANSPORT = 2
FRAMES = SETTLE + WINDOW + LATENCY
# Fixed diagnostic absolute bounds, not physical tolerances/calibration.
LIMIT = Fraction(3, 100000)
CLOCK = Fraction(1, 10**12)


def trace_bytes(lanes, array):
    with localcontext() as ctx:
        ctx.prec = 28
        return ("time_s," + ",".join(lane + "_v" for lane in lanes) + "\n" +
                "".join(str(Decimal(i) / RATE) + "," + ",".join(format(v, ".17g") for v in row) + "\n"
                        for i, row in enumerate(array))).encode("ascii")


def measure(directory, model_path):
    source = source_review(directory)
    audit(source["ledger"])
    model = translate_linear_poly(model_bytes(model_path, TL074_SHA))
    freqs = sorted(f for fs in TONES for f in fs)
    refs = ac_responses({str(d): vendor_deck(model, MASK, FRACTIONS, d, RAIL) for d in (1, 2)},
                        freqs, probes=("out1", "out2"))
    t = np.arange(FRAMES) / RATE
    x = np.zeros((FRAMES, 2))
    y = np.zeros_like(x)
    for d, tones in enumerate(TONES):
        for f, amplitude, phase in zip(tones, AMPS, PHASES):
            x[:, d] += amplitude * np.sin(2 * np.pi * f * t + phase)
            # Independent analytic reconstruction from the actual AC phasor;
            # no fitted samples or candidate output enter the reference.
            drive = amplitude * np.exp(1j * (2 * np.pi * f * (t - TRANSPORT / RATE) + phase))
            gain = np.asarray(refs[str(d + 1)])[freqs.index(f)]
            y += np.imag(drive[:, None] * gain[None, :])
    raw_i, raw_o = trace_bytes(INPUT_HEADER, x), trace_bytes(OUTPUT_HEADER, y)
    inputs = parse_trace(raw_i, INPUT_HEADER, input_trace=True)
    outputs = parse_trace(raw_o, OUTPUT_HEADER)
    grid = validate_shared_grid(inputs, outputs, rate=RATE, clock_limit=CLOCK,
                                clock_uncertainty=Fraction(0))
    descriptor = identity_bytes()
    prediction, bound = predict(inputs, descriptor)
    limits = dict.fromkeys(OUTPUT_HEADER, LIMIT)
    uncertainties = dict.fromkeys(OUTPUT_HEADER, Fraction(0))
    def score(out, transport=TRANSPORT, model_delay=LATENCY):
        return score_window(out, prediction, ScoreWindow(SETTLE, WINDOW, transport, model_delay),
                            limits, uncertainties)
    result = score(outputs)
    controls = {}
    for name, wrong in (("transport_shift", score(outputs, TRANSPORT + 1)),
                        ("model_shift", score(outputs, model_delay=LATENCY - 1)),
                        ("swapped_values", score(parse_trace(trace_bytes(OUTPUT_HEADER, y[:, ::-1]), OUTPUT_HEADER)))):
        controls[name] = wrong["lanes"]
    # A changed named header must refuse independently of scoring.
    try:
        parse_trace(raw_o.replace(b"out1_v,out2_v", b"out2_v,out1_v", 1), OUTPUT_HEADER)
    except ValueError:
        controls["swapped_header_refused"] = True
    else:
        raise ValueError("Swapped header control accepted.")
    return {
        "scope": "synthetic_independent_translated_AC_steady_state_rehearsal",
        "physical_fidelity": "not_run", "whole_circuit_DSP_qualified": False,
        "hardware_verified": False, "independence_of_physical_capture_verified": False,
        "synthetic_capture": True, "original_vendor_model_qualified": False,
        "model_descriptor_sha256": bound["model_sha256"], "translated_model_input_sha256": TL074_SHA,
        "tones_hz": TONES, "amplitudes_v": AMPS, "phases_rad": PHASES,
        "clock_error_s": float(grid), "diagnostic_only_limit_v": float(LIMIT),
        "input_sha256": sha256(raw_i).hexdigest(),
        "output_sha256": sha256(raw_o).hexdigest(), "bound_prediction": bound,
        "result": result, "negative_controls": controls,
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--directory", type=Path, required=True)
    p.add_argument("--tl074", type=Path, required=True)
    args = p.parse_args()
    print(json.dumps(measure(args.directory, args.tl074), sort_keys=True, separators=(",", ":"), allow_nan=False))
