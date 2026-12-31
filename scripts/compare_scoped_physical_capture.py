"""Opt-in exact native numerical comparison of one operator-declared capture.

No hardware, physical provenance, as-built equivalence or independent fit
verification. No caller-supplied prediction, calibration inference or alignment.
"""
import argparse
from decimal import Decimal
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.check_physical_capture_evidence import check_receipt, identifier
from scripts.check_daw_session_evidence import check_file, no_duplicate_keys, require
from scripts.compare_physical_voltage import read_bounded
from scripts.scoped_capture_trace import parse_trace, validate_shared_grid, RATE, MAX_BYTES
from scripts.scoped_capture_score import score_window
from scripts.scoped_capture_plan import load_plan, PLAN_BYTES
from scripts.scoped_capture_calibration import bind_calibration
from scripts.scoped_capture_native import digest
from scripts.scoped_capture_models import resolve_model
from scripts.scoped_capture_setup import bind_setup


def predict(inputs, model):
    return resolve_model(model).predict(inputs, model)


def compare(receipt, held_id, *, require_frozen_setup=False):
    receipt = Path(receipt)
    require(not receipt.is_symlink(), "Receipt must not be a symlink.")
    ident = identifier(held_id, "held-out ID").casefold()
    original = check_receipt(receipt)
    raw = read_bounded(receipt, PLAN_BYTES)
    require(digest(raw) == original["receipt_sha256"], "Receipt changed after validation.")
    data = json.loads(raw, object_pairs_hook=no_duplicate_keys, parse_float=Decimal)
    matches = [pair for pair in data["held_out"] if pair["id"].casefold() == ident]
    require(len(matches) == 1, "Require an explicitly held-out capture.")
    pair = matches[0]
    root = receipt.parent.resolve()

    def artifact(record, bound):
        path = root / check_file(root, record)
        content = read_bounded(path, bound)
        require(digest(content) == record["sha256"], "Artifact changed after validation.")
        return content

    limits = data["predeclared_limits"]
    model = artifact(data["model"], PLAN_BYTES)
    adapter = resolve_model(model)
    plan = load_plan(artifact(limits["record"], PLAN_BYTES), adapter)
    require(digest(model) == plan.model_sha256 == original["model_sha256"], "Receipt model differs from plan.")
    require(plan.sha256 == original["limits_sha256"], "Receipt frozen limits differ from plan.")
    require(not require_frozen_setup or plan.version == 2, "Require frozen setup plan v2.")
    setup = {"setup_metadata_bound": False, "setup_verified": False}
    if plan.version == 2:
        setup = bind_setup(artifact(data["protocol"]["procedure"], PLAN_BYTES), plan, data, pair)
    calibration = data["calibration"]
    calibrated = bind_calibration(artifact(calibration["record"], PLAN_BYTES),
                                   plan, calibration, limits["criteria"])
    require(pair["sample_rate_hz"] == RATE, "Capture sample rate differs from plan.")
    inputs = parse_trace(artifact(pair["input"], MAX_BYTES), adapter.input_channels, input_trace=True)
    outputs = parse_trace(artifact(pair["output"], MAX_BYTES), adapter.output_channels)
    require(len(inputs.times) == len(outputs.times) == plan.frames, "Capture frame count differs from plan.")
    grid = validate_shared_grid(inputs, outputs, rate=RATE, clock_limit=plan.clock_limit,
                                clock_uncertainty=calibrated["clock_uncertainty"])
    prediction, bound = predict(inputs, model)
    score = score_window(outputs, prediction, plan.window, plan.voltage_limits,
                         calibrated["voltage_uncertainties"])
    require(bound["prediction_sha256"] == score["prediction_sha256"] and
            bound["timestamped_input_sha256"] == inputs.sha256 and
            bound["model_sha256"] == plan.model_sha256 and bound["prediction_model_bound"] is True,
            "Actual bound prediction and score identity differ.")
    # Revalidate original receipt and every hashed artifact before reporting.
    require(check_receipt(receipt) == original, "Receipt or evidence changed during comparison.")
    return {
        "scope": "actual_scoped_native_numeric_only_conditioned_on_operator_declaration",
        "held_out_id": pair["id"], "receipt_sha256": original["receipt_sha256"],
        "model_schema": adapter.schema, "plan_version": plan.version,
        "frozen_setup": setup, "input_channels": list(adapter.input_channels),
        "output_channels": list(adapter.output_channels),
        "model_sha256": plan.model_sha256, "limits_sha256": plan.sha256,
        "calibration_sha256": calibrated["calibration_sha256"],
        "input_sha256": inputs.sha256, "output_sha256": outputs.sha256,
        "clock_error_s": float(grid), "clock_uncertainty_s": float(calibrated["clock_uncertainty"]),
        "prediction_model_bound": True, "bound_prediction": bound, "score": score,
        "hardware_verified": False, "fit_verified": False, "independence_verified": False,
        "calibration_verified": False, "whole_circuit_DSP_qualified": False,
        "physical_fidelity": "not_verified",
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("receipt", type=Path)
    p.add_argument("held_out_id")
    p.add_argument("--require-frozen-setup", action="store_true", help="Refuse legacy plan v1.")
    args = p.parse_args()
    try:
        result = compare(args.receipt, args.held_out_id, require_frozen_setup=args.require_frozen_setup)
    except (OSError, ValueError, RecursionError) as exc:
        p.exit(2, f"Comparison refused: {exc}\n")
    print(json.dumps(result, sort_keys=True, allow_nan=False))
