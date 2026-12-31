"""Bind a single fixed Attenuverter capture profile to the trusted native runner.

This is a numerical-only model adapter; no physical receipt is accepted here.
"""
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from scripts.compare_physical_voltage import require, read_bounded
from scripts.export_scoped_attenuverter import select, SOURCE_SHA, WITNESS_SHA, SIM_SHA
from scripts.check_scoped_attenuverter_portability import witness_bank
from scripts.run_scoped_attenuverter import run, INPUT_HEADER, OUTPUT_HEADER
from scripts.scoped_capture_trace import Trace, RATE, MAX_BYTES
from scripts.scoped_capture_score import parse_prediction

RAIL = 12
MASK = (True, True, True)
FRACTIONS = (.1, .9)
LATENCY = 64
PROFILE = "len-popp-dual-attenuverter-scoped-causal-reference"


def digest(data):
    return sha256(data).hexdigest()


def identity_bytes():
    """Canonical descriptor of existing, exact, qualified source and fixed settings."""
    profile, host, _ = select(RAIL, MASK, FRACTIONS)
    witness = witness_bank()[(RAIL, MASK, FRACTIONS)]
    data = {
        "schema": "scoped-capture-attenuverter-model-v1", "profile": PROFILE,
        "rail_v": RAIL, "jack_mask_J1_J3_J2": list(MASK),
        "gain_resistance_fractions": list(FRACTIONS),
        "patched_input_source_ohm": 0, "external_output_load_ohm": [100000, 100000],
        "base_rate_hz": RATE, "internal_rate_hz": 384000, "model_delay_samples": LATENCY,
        "input_channels": list(INPUT_HEADER), "output_channels": list(OUTPUT_HEADER),
        "source_sha256": digest(profile["source"].encode()),
        "harness_sha256": digest(host.encode()),
        "source_receipt_sha256": SOURCE_SHA, "portability_receipt_sha256": WITNESS_SHA,
        "simultaneous_receipt_sha256": SIM_SHA, "original_host_identity": profile["original_identity"],
        "trace_witness": witness["trace_witness"],
        "AC_deviation_only": True, "physical_fidelity": "not_run",
        "whole_circuit_DSP_qualified": False, "DC_offset_qualified": False,
    }
    return (json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def predict(inputs, model):
    """Run trusted source from zero state on all input rows in a private temp dir."""
    require(isinstance(inputs, Trace) and inputs.lanes == INPUT_HEADER, "Exact input lanes required.")
    expected = identity_bytes()
    require(isinstance(model, bytes) and model == expected, "Exact declared model descriptor differs.")
    descriptor = json.loads(expected)
    data = inputs.runner_csv()
    with TemporaryDirectory(prefix="scoped-capture-attenuverter-") as tmp:
        root = Path(tmp)
        source, destination = root / "input.csv", root / "run"
        source.write_bytes(data)
        report = run(RAIL, MASK, FRACTIONS, RATE, source, destination)
        raw_report = read_bounded(destination / "report.json", 262144)
        require(json.loads(raw_report) == report, "Runner report differs.")
        prediction = read_bounded(destination / "output.csv", MAX_BYTES)
    required = {
        "profile": PROFILE, "status": "scoped_reference", "input_sha256": digest(data),
        "output_sha256": digest(prediction), "input_frames": len(inputs.times),
        "output_frames": len(inputs.times), "sample_rate_hz": RATE, "latency_samples": LATENCY,
        "input_channels": list(INPUT_HEADER), "output_channels": list(OUTPUT_HEADER),
        "rail_v": RAIL, "jack_mask_J1_J3_J2": list(MASK),
        "gain_resistance_fractions": list(FRACTIONS),
        "external_output_load_ohm": [100000, 100000],
        "AC_deviation_only": True, "DC_offset_qualified": False,
        "whole_circuit_DSP_qualified": False, "physical_fidelity": "not_run",
    }
    require(all(key in report and report[key] == value for key, value in required.items()),
            "Runner profile, scope or input/output identity differs.")
    original, actual = descriptor["original_host_identity"], report["host_identity"]
    require(set(original) == set(actual) and all(actual[k] == v for k, v in original.items() if k != "compiler"),
            "Actual compiled host identity differs.")
    qualification = report["compiler_qualification"]
    require(qualification["witness_sha256"] == WITNESS_SHA and
            qualification["trace_witness"] == descriptor["trace_witness"] and
            qualification["actual_compiler"] == actual["compiler"] and
            qualification["original_compiler"] == original["compiler"],
            "Exact compiler witness differs.")
    parse_prediction(prediction, OUTPUT_HEADER, len(inputs.times))
    return prediction, {
        "scope": "actual_scoped_native_runner_numerical_only",
        "model_sha256": digest(expected), "timestamped_input_sha256": inputs.sha256,
        "runner_input_sha256": digest(data), "prediction_sha256": digest(prediction),
        "runner_report_sha256": digest(raw_report), "frames": len(inputs.times),
        "model_delay_samples": LATENCY, "compiler_qualification": qualification,
        "host_identity": actual, "prediction_model_bound": True,
        "hardware_verified": False, "fit_verified": False, "independence_verified": False,
    }


if __name__ == "__main__":
    import sys
    if len(sys.argv) != 1:
        raise SystemExit("Use python -m scripts.scoped_capture_attenuverter; no arguments.")
    sys.stdout.buffer.write(identity_bytes())
