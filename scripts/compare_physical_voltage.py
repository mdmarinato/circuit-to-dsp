"""Experimental byte-bound numerical comparison; never verifies physical provenance."""
import argparse
from decimal import Decimal
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import re

if __package__:
    from .check_physical_capture_evidence import check_receipt, identifier, no_duplicate_keys, require
else:
    from check_physical_capture_evidence import check_receipt, identifier, no_duplicate_keys, require

MAX_BYTES = 2 * 1024 * 1024
MAX_ROWS = 32768
NUMBER = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")


def read_bounded(path, limit):
    require(path.is_file(), "Expected a regular file.")
    with path.open("rb") as stream:
        raw = stream.read(limit + 1)
    require(len(raw) <= limit, "Input exceeds byte limit.")
    return raw


def exact_number(token):
    require(len(token) <= 48 and NUMBER.fullmatch(token), "Expected a bounded decimal.")
    value = Decimal(token)
    decimal = value.as_tuple()
    require(len(decimal.digits) <= 32 and -48 <= decimal.exponent <= 24 and
            (value.is_zero() or -36 <= value.adjusted() <= 9),
            "Numeric precision or exponent outside bounds.")
    return Fraction(value)


def read_trace(raw, label):
    lines = raw.decode("ascii").split("\n")
    if lines[-1] == "":
        lines.pop()
    require(3 <= len(lines) <= MAX_ROWS + 1, "Invalid number of CSV rows.")
    require(lines[0].removesuffix("\r") == "time_s," + label, "Invalid SI CSV header.")
    time, values = [], []
    for line in lines[1:]:
        cells = line.removesuffix("\r").split(",")
        require(len(cells) == 2 and all(len(c) <= 48 and NUMBER.fullmatch(c) for c in cells),
                "Expected two numeric SI CSV cells.")
        t, v = map(exact_number, cells)
        require(abs(t) <= 10**9 and abs(v) <= 10**6,
                "CSV value outside finite time/voltage bounds.")
        require(not time or t > time[-1], "Timestamps must be strictly ascending.")
        time.append(t)
        values.append(v)
    return time, values


def compare(receipt, held_id, prediction):
    identity = identifier(held_id, "held-out ID").casefold()
    validated = check_receipt(receipt)
    raw = read_bounded(receipt, 262144)
    require(sha256(raw).hexdigest() == validated["receipt_sha256"], "Receipt changed after validation.")
    data = json.loads(raw, object_pairs_hook=no_duplicate_keys, parse_float=Decimal)
    matches = [entry for entry in data["held_out"] if entry["id"].casefold() == identity]
    require(len(matches) == 1, "Only an explicitly held-out capture may be compared.")
    pair = matches[0]
    limits = data["predeclared_limits"]["criteria"]
    uncertainty = data["calibration"]["uncertainty"]
    def criterion(name, unit):
        rule = limits.get(name, {})
        require(rule.get("unit") == unit and rule.get("operator") == "<=" and
                rule["value"] >= 0, f"Missing or invalid {name} <= {unit} criterion.")
        return exact_number(str(rule["value"])), exact_number(str(uncertainty[name]["value"]))

    limit, u = criterion("max_abs_voltage_error", "V")
    dt = Fraction(1, pair["sample_rate_hz"])
    time_limit, time_u = criterion("time_grid_error_s", "s")
    require(time_limit < dt / 2, "Clock tolerance must be below half a sample.")
    root = receipt.parent.resolve()
    def measured(key, label):
        record = pair[key]
        content = read_bounded(root / record["path"], MAX_BYTES)
        require(sha256(content).hexdigest() == record["sha256"], "Capture changed after validation.")
        return read_trace(content, label)

    ti, _ = measured("input", "vin_v")
    to, output = measured("output", "vout_v")
    pred = read_bounded(prediction, MAX_BYTES)
    tp, predicted = read_trace(pred, "vout_pred_v")
    require(ti == to == tp, "Input, output and prediction time grids differ.")
    # Both local step and cumulative sample clock must meet the frozen limit.
    grid_error = max(max(abs((b - a) - dt) for a, b in zip(ti, ti[1:])),
                     max(abs((t - ti[0]) - index * dt) for index, t in enumerate(ti)))
    require(grid_error + time_u <= time_limit, "Time grid exceeds the frozen tolerance.")
    error = max(abs(a - b) for a, b in zip(output, predicted))
    verdict = ("matched" if error + u <= limit else
               "outside" if max(0, error - u) > limit else "indeterminate")
    return {"scope": "numeric_only_conditioned_on_declared_capture_and_calibration",
            "voltage_verdict": verdict, "held_out_id": pair["id"], "rows": len(output),
            "sample_rate_hz": pair["sample_rate_hz"], "time_grid_error_s": float(grid_error),
            "max_abs_voltage_error_v": float(error), "voltage_uncertainty_v": float(u),
            "voltage_limit_v": float(limit),
            "prediction_sha256": sha256(pred).hexdigest(), "model_sha256": validated["model_sha256"],
            "receipt_sha256": validated["receipt_sha256"], "hardware_verified": False,
            "fit_verified": False, "independence_verified": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt", type=Path)
    parser.add_argument("held_out_id")
    parser.add_argument("prediction", type=Path)
    args = parser.parse_args()
    try:
        result = compare(args.receipt, args.held_out_id, args.prediction)
    except (ValueError, OSError) as exc:
        parser.exit(2, f"Comparison refused: {exc}\n")
    print(json.dumps(result, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
