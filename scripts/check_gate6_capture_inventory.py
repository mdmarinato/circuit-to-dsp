"""Inventory the loaded-RC bench CSVs without assessing the physical result."""

import argparse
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


def inventory(directory):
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
    return {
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, nargs="?")
    parser.add_argument("--list-expected", action="store_true")
    args = parser.parse_args()
    if args.list_expected and args.directory is None:
        print("\n".join(capture_names()))
        return 0
    if args.directory is None or args.list_expected:
        parser.error("give a capture directory or --list-expected")
    try:
        report = inventory(args.directory)
    except (OSError, ValueError) as error:
        parser.exit(2, f"Inventory failed: {error}\n")
    print(json.dumps(report, indent=2))
    return 0 if report["required_trial_files_complete"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
