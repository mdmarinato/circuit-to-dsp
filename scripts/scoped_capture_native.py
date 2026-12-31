"""Common exact byte binding for scoped native prediction adapters.

The adapter supplies a fixed trusted in-process runner and corroborating
frozen profile identities; this module never executes a caller-supplied path.
"""
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from scripts.compare_physical_voltage import require, read_bounded
from scripts.scoped_capture_trace import Trace, RATE, MAX_BYTES
from scripts.scoped_capture_score import parse_prediction


def digest(raw):
    return sha256(raw).hexdigest()


def canonical(data):
    return (json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def run_bound(inputs, model, expected, runner, report_fields, qualification_fields,
              output_header, witness_hash_field, witness_field):
    """Validate actual runner bytes, report, source identities and frozen witness."""
    descriptor = json.loads(expected)
    require(isinstance(inputs, Trace) and inputs.lanes == tuple(descriptor["input_channels"]),
            "Exact input lanes required.")
    require(isinstance(model, bytes) and model == expected, "Exact declared model descriptor differs.")
    data = inputs.runner_csv()
    with TemporaryDirectory(prefix="scoped-capture-native-") as tmp:
        root = Path(tmp)
        source, destination = root / "input.csv", root / "run"
        source.write_bytes(data)
        report = runner(source, destination)
        raw_report = read_bounded(destination / "report.json", 262144)
        require(json.loads(raw_report) == report, "Runner report differs.")
        prediction = read_bounded(destination / "output.csv", MAX_BYTES)
    required = {
        "profile": descriptor["profile"], "status": "scoped_reference",
        "input_sha256": digest(data), "output_sha256": digest(prediction),
        "input_frames": len(inputs.times), "output_frames": len(inputs.times),
        "sample_rate_hz": RATE, "latency_samples": descriptor["model_delay_samples"],
        "input_channels": list(inputs.lanes),
        "whole_circuit_DSP_qualified": False, "physical_fidelity": "not_run",
        **report_fields,
    }
    require(all(key in report and report[key] == value for key, value in required.items()),
            "Runner profile, scope or input/output identity differs.")
    original, actual = descriptor["original_host_identity"], report["host_identity"]
    require(set(original) == set(actual) and all(actual[k] == v for k, v in original.items() if k != "compiler"),
            "Actual compiled host identity differs.")
    qualification = report["compiler_qualification"]
    require(qualification[witness_hash_field] == descriptor["portability_receipt_sha256"] and
            qualification[witness_field] == descriptor["trace_witness"] and
            qualification["actual_compiler"] == actual["compiler"] and
            qualification["original_compiler"] == original["compiler"] and
            all(qualification.get(k) == v for k, v in qualification_fields.items()),
            "Exact compiler witness differs.")
    parse_prediction(prediction, output_header, len(inputs.times))
    return prediction, {
        "scope": "actual_scoped_native_runner_numerical_only",
        "model_sha256": digest(expected), "timestamped_input_sha256": inputs.sha256,
        "runner_input_sha256": digest(data), "prediction_sha256": digest(prediction),
        "runner_report_sha256": digest(raw_report), "frames": len(inputs.times),
        "model_delay_samples": descriptor["model_delay_samples"],
        "compiler_qualification": qualification, "host_identity": actual,
        "prediction_model_bound": True, "hardware_verified": False,
        "fit_verified": False, "independence_verified": False,
    }
