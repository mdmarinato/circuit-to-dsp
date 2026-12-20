"""Compare fixed series-parallel circuits with chowdsp_wdf, compiled Vult and ngspice."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from circuit2vult.automatic import convert
from circuit2vult.validate import UnverifiedBlock
from scripts.report_rc_fidelity import digest


def measure(path, header):
    with TemporaryDirectory() as tmp:
        report = convert(path, Path(tmp) / "verified", wdf_header=header)
    if "wdf" not in report:
        raise ValueError("The Vult baseline failed verification.")
    return dict(report["wdf"], input_sha256=report["input_sha256"], vult="passed")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--header", type=Path, required=True)
    parser.add_argument("circuit", nargs="?", type=Path, help="Default to all bundled netlists.")
    args = parser.parse_args()
    header = args.header.read_bytes()
    paths = [args.circuit] if args.circuit else sorted((ROOT / "examples").glob("*.cir"))
    cases = {}
    for path in paths:
        try:
            cases[path.name] = measure(path, header)
        except (ValueError, OSError, RuntimeError, UnverifiedBlock, subprocess.SubprocessError) as exc:
            cases[path.name] = {"status": "failed", "reason": str(exc)}
    statuses = [case["status"] for case in cases.values()]
    print(json.dumps({"hardware": "not_run",
                      "header_sha256": digest(header), "cases": cases}, indent=2, allow_nan=False))
    return 0 if "passed" in statuses and "failed" not in statuses else 1


if __name__ == "__main__":
    sys.exit(main())
