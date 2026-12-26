"""Held-level compressor retrigger holdout: voltages only, no media."""
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from scripts.check_factory_compressor import SOURCE, native_backend, render, spice_response


RATES = (44100, 48000, 96000)
# Between the strong pulses, a medium pulse rises but stays below the
# detector's existing voltage. A history-aware detector keeps releasing.
EDGES = ((0, 0.), (11.7, .92), (43.2, -.09), (70.3, .36),
         (82.6, -.88), (106.4, .07), (151.3, 0.))
END_MS = 178.1


def held_steps(rate):
    time = np.arange(round(END_MS * rate / 1000)) / rate
    drive = np.zeros_like(time)
    indices = []
    for millis, level in EDGES:
        i = round(millis * rate / 1000)
        drive[i:] = level
        indices.append(i)
    return time, drive, indices


def wrong_edge_detector(drive, rate):
    """Select attack/release on input edge direction rather than detector voltage."""
    e = previous_input = 0.
    time_constant = .080
    output = []
    for x in drive:
        magnitude = abs(x)
        if magnitude > previous_input:
            time_constant = .010
        elif magnitude < previous_input:
            time_constant = .080
        output.append(e)
        e = magnitude + (e - magnitude) * np.exp(-1 / (rate * time_constant))
        previous_input = magnitude
    return np.asarray(output)


def probe(rate, native):
    t, x, edges = held_steps(rate)
    env, out = render(native, rate, x, 64)
    split_env, split_out = render(native, rate, x, 127)
    mirror_env, mirror_out = render(native, rate, -x, 157)
    if not (np.array_equal(env, split_env) and np.array_equal(out, split_out)
            and np.array_equal(env, mirror_env) and np.array_equal(-out, mirror_out)):
        raise ValueError("Block partitioning or polarity symmetry changed.")
    e1, y1 = spice_response(t, x, rate, 8)
    e2, y2 = spice_response(t, x, rate, 16)
    low, high, stop = edges[3:6]
    # Compare continuous envelope before the next edge. A medium
    # positive input step must not switch the discharging detector to attack.
    if not (e2[low] > abs(x[low]) and np.all(np.diff(e2[low:high]) < 0)
            and e2[high] < abs(x[high]) and np.all(np.diff(e2[high:stop]) > 0)):
        raise ValueError("The independent reference did not exercise both retrigger conditions.")
    record = {"sample_rate_hz": rate, "medium_input_v": float(x[low]),
              "detector_at_medium_edge_v": float(e2[low]),
              "detector_at_strong_edge_v": float(e2[high]),
              "max_envelope_error_v": float(max(abs(env-e2))),
              "max_output_error_v": float(max(abs(out-y2))),
              "native_refinement_envelope_v": float(max(abs(e1-e2))),
              "native_refinement_output_v": float(max(abs(y1-y2))),
              "edge_trigger_mutant_error_v": float(max(abs(wrong_edge_detector(x, rate)[low:high]-e2[low:high])))}
    if not (record["max_envelope_error_v"] < .0002 and record["max_output_error_v"] < .0003
            and record["native_refinement_envelope_v"] < .00005
            and record["native_refinement_output_v"] < .000075
            and record["edge_trigger_mutant_error_v"] > .05):
        raise ValueError(f"Retrigger holdout did not pass: {record}")
    return record


def study():
    with TemporaryDirectory(prefix="c2d-compressor-retrigger-") as folder:
        native = native_backend(SOURCE, Path(folder), "retrigger")
        return {"scope": "owned_feedforward_numeric_dc_retrigger_only",
                "source_sha256": sha256(SOURCE).hexdigest(),
                "rates": [probe(rate, native) for rate in RATES]}


if __name__ == "__main__":
    print(json.dumps(study(), indent=2))
