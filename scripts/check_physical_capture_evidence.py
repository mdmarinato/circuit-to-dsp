"""Check local physical-capture receipt metadata and hashes, not hardware or fit."""
import argparse
from datetime import datetime
from hashlib import sha256
import json
import math
from pathlib import Path
import re

if __package__:
    from .check_daw_session_evidence import check_file, keys, no_duplicate_keys, nonempty, require
else:
    from check_daw_session_evidence import check_file, keys, no_duplicate_keys, nonempty, require

IDENTIFIER = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}")
UTC = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z")


def instant(value, label):
    require(isinstance(value, str) and UTC.fullmatch(value), f"Invalid UTC {label}.")
    return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")


def identifier(value, label):
    require(isinstance(value, str) and IDENTIFIER.fullmatch(value), f"Invalid {label}.")
    return value


def finite(value, label, low=-1e100, high=1e100):
    require(type(value) in (int, float) and low <= value <= high and math.isfinite(value),
            f"Invalid finite {label}.")


def check_receipt(receipt_path):
    root = receipt_path.parent.resolve()
    with receipt_path.open("rb") as stream:
        raw = stream.read(262145)
    require(len(raw) <= 262144, "Receipt exceeds 256 KiB.")
    data = json.loads(raw, object_pairs_hook=no_duplicate_keys)
    keys(data, {"version", "kind", "provenance", "as_built", "model", "protocol",
                "calibration", "predeclared_limits", "fit", "held_out"}, "receipt")
    require(type(data["version"]) is int and data["version"] == 1, "Unsupported version.")
    require(data["kind"] == "physical_capture" and data["provenance"] == "operator_declared_physical",
            "Only operator-declared physical captures belong in this receipt; not synthetic or simulated data.")
    used_paths, used_hashes = set(), set()

    def artifact(record):
        path = check_file(root, record)
        digest = record["sha256"]
        require(path not in used_paths and digest not in used_hashes,
                f"Artifact reused, including byte-identical copies: {path}")
        used_paths.add(path)
        used_hashes.add(digest)
        return digest

    as_built = data["as_built"]
    keys(as_built, {"revision", "unit_id", "record"}, "as-built")
    for field in ("revision", "unit_id"):
        nonempty(as_built, field)
    artifact(as_built["record"])
    model_sha256 = artifact(data["model"])
    protocol = data["protocol"]
    keys(protocol, {"stimulus", "load", "controls", "routing", "procedure"}, "protocol")
    for field in ("stimulus", "load", "controls", "routing"):
        nonempty(protocol, field)
    artifact(protocol["procedure"])

    calibration = data["calibration"]
    keys(calibration, {"instrument", "performed_utc", "record", "uncertainty"}, "calibration")
    nonempty(calibration, "instrument")
    calibration_time = instant(calibration["performed_utc"], "calibration time")
    artifact(calibration["record"])
    uncertainty = calibration["uncertainty"]
    require(isinstance(uncertainty, dict) and uncertainty, "Calibration uncertainty is required.")
    limits = data["predeclared_limits"]
    keys(limits, {"frozen_utc", "record", "criteria"}, "predeclared limits")
    frozen_time = instant(limits["frozen_utc"], "limits freeze time")
    limits_sha256 = artifact(limits["record"])
    criteria = limits["criteria"]
    require(isinstance(criteria, dict) and 1 <= len(criteria) <= 32 and
            set(criteria) == set(uncertainty), "Each limit needs one matching calibration uncertainty.")
    for name, criterion in criteria.items():
        identifier(name, "criterion ID")
        keys(criterion, {"operator", "value", "unit"}, f"{name} limit")
        require(criterion["operator"] in ("<=", ">="), "Use an explicit limit operator.")
        finite(criterion["value"], f"{name} limit")
        unit = nonempty(criterion, "unit")
        item = uncertainty[name]
        keys(item, {"value", "unit"}, f"{name} uncertainty")
        finite(item["value"], f"{name} uncertainty", 0)
        require(nonempty(item, "unit") == unit, "Limit and uncertainty units must match.")

    used_ids = set()
    for group in ("fit", "held_out"):
        records = data[group]
        require(isinstance(records, list) and (1 if group == "held_out" else 0) <= len(records) <= 128,
                f"Invalid {group} measurement list; at least one held-out pair is required.")
        for record in records:
            keys(record, {"id", "captured_utc", "sample_rate_hz", "conditions", "input", "output"},
                 "paired capture")
            ident = identifier(record["id"], "measurement ID").casefold()
            require(ident not in used_ids, "Measurement ID reused in or across fit and held-out sets.")
            used_ids.add(ident)
            captured = instant(record["captured_utc"], "capture time")
            require(calibration_time <= captured, "Capture predates the declared calibration.")
            if group == "held_out":
                require(frozen_time < captured, "Held-out capture must follow the declared limits freeze.")
            rate = record["sample_rate_hz"]
            require(type(rate) is int and 1000 <= rate <= 10000000, "Invalid declared sample rate.")
            nonempty(record, "conditions")
            artifact(record["input"])
            artifact(record["output"])
    return {"scope": "metadata_and_file_hashes_only", "hardware_verified": False,
            "fit_verified": False, "independence_verified": False,
            "receipt_sha256": sha256(raw).hexdigest(), "model_sha256": model_sha256,
            "limits_sha256": limits_sha256, "fit_pairs": len(data["fit"]),
            "held_out_pairs": len(data["held_out"]), "artifacts": len(used_paths)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(check_receipt(args.receipt), indent=2))
    except (OSError, ValueError, RecursionError) as exc:
        parser.exit(1, f"Receipt rejected: {exc}\n")


if __name__ == "__main__":
    main()
