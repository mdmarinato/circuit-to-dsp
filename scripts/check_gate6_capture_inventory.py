"""Inventory the loaded-RC bench CSVs without assessing the physical result."""

import argparse
import csv
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path

AC_FREQUENCIES_HZ = (100, 300, 700, 1100, 1600, 2000, 2500, 3000)
AC_LEVELS_MVPP = (200, 800)
REPEATS = (1, 2, 3)
HEADER = b"time_s,in_v,out_v"
MAX_BYTES = 64 * 1024 * 1024


def capture_names():
    return (
        *(f"ac-{hz}hz-{level}mvpp-r{repeat}.csv"
          for hz in AC_FREQUENCIES_HZ for level in AC_LEVELS_MVPP for repeat in REPEATS),
        *(f"step-r{repeat}.csv" for repeat in REPEATS),
        "no-load-100hz.csv",
    )


def fingerprint(path):
    digest, size = sha256(), 0
    with path.open("rb") as stream:
        header = stream.readline(len(HEADER) + 3)
        if header not in (HEADER + b"\n", HEADER + b"\r\n"):
            raise ValueError("expected the exact normalized CSV header")
        digest.update(header)
        size = len(header)
        while chunk := stream.read(256 * 1024):
            size += len(chunk)
            if size > MAX_BYTES:
                raise ValueError("CSV exceeds the 64 MiB limit")
            digest.update(chunk)
    if size == len(header):
        raise ValueError("CSV has no data")
    return digest.hexdigest(), size


def check_capture_samples(path, expected_digest):
    """Use the existing readers; never infer the actual excitation frequency."""
    from scripts.inspect_gate6_scope_csv import read_scope_capture, voltage_samples_sha256
    from scripts.inspect_gate6_scope_step import inspect_capture

    capture = read_scope_capture(path)
    raw, t, vin, vout, span, rate = capture
    if sha256(raw).hexdigest() != expected_digest:
        raise ValueError("capture changed since inventory; rerun on a fixed folder")
    samples_digest = voltage_samples_sha256(vin, vout)
    if path.name.startswith("step-"):
        step = inspect_capture(capture)
        return {"status": "step_metrics_readable", "sample_rate_hz": rate,
                "samples": len(t), "span_s": span,
                "out_rise_time_10_90_s": step["out_rise_time_10_90_s"],
                "voltage_samples_sha256": samples_digest}
    nominal = 100 if path.name == "no-load-100hz.csv" else int(path.name.split("-")[1][:-2])
    # If even the fastest permitted frequency cannot yield 20 cycles,
    # this capture is definitely short. The full AC fit requires the
    # independently measured frequency, not this filename.
    if span < (20 - 1e-8) / (nominal * 1.005):
        raise ValueError("capture too short for 20 cycles anywhere in the allowed frequency band")
    if rate < 200_000 * (1 - 1e-8):
        raise ValueError("AC capture requires at least 200 ksample/s")
    return {"status": "inspect_with_measured_frequency", "nominal_frequency_hz": nominal,
            "samples": len(t), "sample_rate_hz": rate, "span_s": span,
            "voltage_samples_sha256": samples_digest}


def inventory(directory, *, check_samples=False):
    if not directory.is_dir():
        raise ValueError("capture directory does not exist")
    expected = capture_names()
    missing, invalid, present, groups = [], {}, {}, defaultdict(list)
    for name in expected:
        path = directory / name
        if path.is_symlink():
            invalid[name] = "use a local file, not a symbolic link"
        elif not path.exists():
            missing.append(name)
        elif not path.is_file():
            invalid[name] = "expected a regular CSV file"
        else:
            try:
                digest, size = fingerprint(path)
            except (OSError, ValueError) as error:
                invalid[name] = str(error)
                continue
            present[name] = {"sha256": digest, "bytes": size}
            groups[digest].append(name)
    duplicates = [names for names in groups.values() if len(names) > 1]
    extras = sorted(path.name for path in directory.glob("*.csv")
                    if path.name not in expected)
    result = {
        "scope": "required_trial_file_inventory_only",
        "acceptance": "not_assessed",
        "expected_trial_count": len(expected),
        "present_with_csv_header_count": len(present),
        "required_trial_files_complete": not (missing or invalid or duplicates),
        "missing": missing,
        "invalid": invalid,
        "duplicate_bytes": duplicates,
        "other_csvs_not_assessed": extras,
        "present": present,
    }
    if check_samples:
        passed, samples_invalid = {}, {}
        for name, entry in present.items():
            try:
                passed[name] = check_capture_samples(directory / name, entry["sha256"])
            except (OSError, ValueError, csv.Error) as exc:
                samples_invalid[name] = str(exc)
        by_samples = defaultdict(list)
        for name, report in passed.items():
            by_samples[report["voltage_samples_sha256"]].append(name)
        duplicates_samples = [names for names in by_samples.values() if len(names) > 1]
        result["capture_preflight"] = {
            "scope": "sample_axis_and_step_shape_preflight_only",
            "checked": len(present),
            "all_required_trials_readable": (len(passed) == len(expected)
                                             and not duplicates and not duplicates_samples),
            "duplicate_voltage_samples": duplicates_samples,
            "readable": passed,
            "invalid": samples_invalid,
        }
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, nargs="?")
    parser.add_argument("--list-expected", action="store_true")
    parser.add_argument("--check-samples", action="store_true",
                        help="Check sample axes and step shape without scoring performance.")
    args = parser.parse_args()
    if args.list_expected and args.directory is None and not args.check_samples:
        print("\n".join(capture_names()))
        return 0
    if args.directory is None or args.list_expected:
        parser.error("give a capture directory or --list-expected")
    try:
        report = inventory(args.directory, check_samples=args.check_samples)
    except (OSError, ValueError) as error:
        parser.exit(2, f"Inventory failed: {error}\n")
    print(json.dumps(report, indent=2))
    complete = report["required_trial_files_complete"]
    if args.check_samples:
        complete = complete and report["capture_preflight"]["all_required_trials_readable"]
    return 0 if complete else 1


if __name__ == "__main__":
    raise SystemExit(main())
