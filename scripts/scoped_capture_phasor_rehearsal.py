"""Independent synthetic AC phasor reconstruction and native comparison.

Not real acquisition or a transient: refs are actual translated-model AC
observations at the specified test tones; only the declared settled window
is compared. Diagnostic limits are not physical acceptance tolerances.
"""
from fractions import Fraction
import numpy as np

from scripts.check_scoped_capture_attenuverter import trace_bytes
from scripts.scoped_capture_trace import parse_trace, validate_shared_grid, RATE
from scripts.scoped_capture_score import score_window, ScoreWindow
from scripts.scoped_capture_native import digest

SETTLE = 48000
WINDOW = 4800
TRANSPORT = 2
LATENCY = 64
FRAMES = SETTLE + WINDOW + LATENCY
LIMIT = Fraction(3, 100000)
CLOCK = Fraction(1, 10**12)
AMPS = (.006, .004)
PHASES = (.17, -.43)


def compare_phasors(adapter, tones, refs, *, extra_swapped_order=None):
    freqs = sorted(f for fs in tones for f in fs)
    if len(freqs) != len(set(freqs)) or len(tones) != len(adapter.input_channels):
        raise ValueError("Require disjoint named input tones.")
    t = np.arange(FRAMES) / RATE
    x = np.zeros((FRAMES, len(adapter.input_channels)))
    y = np.zeros((FRAMES, len(adapter.output_channels)))
    for d, fs in enumerate(tones):
        target = np.asarray(refs[str(d)])
        if target.shape != (len(freqs), len(adapter.output_channels)) or not np.isfinite(target).all():
            raise ValueError("Translated reference observations differ.")
        for f, amplitude, phase in zip(fs, AMPS, PHASES):
            x[:, d] += amplitude * np.sin(2*np.pi*f*t + phase)
            drive = amplitude * np.exp(1j * (2*np.pi*f*(t-TRANSPORT/RATE) + phase))
            y += np.imag(drive[:, None] * target[freqs.index(f)][None, :])
    raw_i, raw_o = trace_bytes(adapter.input_channels, x), trace_bytes(adapter.output_channels, y)
    inputs = parse_trace(raw_i, adapter.input_channels, input_trace=True)
    outputs = parse_trace(raw_o, adapter.output_channels)
    grid = validate_shared_grid(inputs, outputs, rate=RATE, clock_limit=CLOCK,
                                clock_uncertainty=Fraction(0))
    model = adapter.identity_bytes()
    prediction, bound = adapter.predict(inputs, model)
    limits = dict.fromkeys(adapter.output_channels, LIMIT)
    uncertainty = dict.fromkeys(adapter.output_channels, Fraction(0))
    def score(out, transport=TRANSPORT, model_delay=LATENCY):
        return score_window(out, prediction, ScoreWindow(SETTLE, WINDOW, transport, model_delay),
                            limits, uncertainty)
    result = score(outputs)
    controls = {
        "transport_shift": score(outputs, TRANSPORT+1)["lanes"],
        "model_shift": score(outputs, model_delay=LATENCY-1)["lanes"],
        "swapped_values": score(parse_trace(trace_bytes(adapter.output_channels, y[:, ::-1]),
                                             adapter.output_channels))["lanes"],
    }
    if extra_swapped_order is not None:
        order = tuple(extra_swapped_order)
        if sorted(order) != list(range(len(adapter.output_channels))):
            raise ValueError("Invalid additional synthetic lane permutation.")
        altered = parse_trace(trace_bytes(adapter.output_channels, y[:, order]), adapter.output_channels)
        controls["cross_bus_swapped_values"] = score(altered)["lanes"]
    original = "time_s," + ",".join(k+"_v" for k in adapter.output_channels)
    reversed_header = "time_s," + ",".join(k+"_v" for k in adapter.output_channels[::-1])
    try:
        parse_trace(raw_o.replace(original.encode(), reversed_header.encode(), 1), adapter.output_channels)
    except ValueError:
        controls["swapped_header_refused"] = True
    else:
        raise ValueError("Swapped header was accepted.")
    return {
        "scope": "synthetic_independent_translated_AC_steady_state_rehearsal",
        "model_schema": adapter.schema, "model_descriptor_sha256": digest(model),
        "physical_fidelity": "not_run", "whole_circuit_DSP_qualified": False,
        "hardware_verified": False, "independence_of_physical_capture_verified": False,
        "synthetic_capture": True, "original_vendor_model_qualified": False,
        "tones_hz": tones, "amplitudes_v": AMPS, "phases_rad": PHASES,
        "clock_error_s": float(grid), "diagnostic_only_limit_v": float(LIMIT),
        "input_sha256": digest(raw_i), "output_sha256": digest(raw_o),
        "bound_prediction": bound, "result": result, "negative_controls": controls,
    }
