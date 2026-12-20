"""Compare fixed passive circuits with Vult, ngspice and optionally chowdsp_wdf."""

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


def measure(path, header):
    with TemporaryDirectory() as tmp:
        report = convert(path, Path(tmp) / "verified", wdf=True, wdf_header=header)
    if "wdf" not in report:
        raise ValueError("The Vult baseline failed verification.")
    return dict(report["wdf"], input_sha256=report["input_sha256"], vult="passed")


def write_view(path, cases):
    sweeps = {name: case["sweep"] for name, case in cases.items() if case["status"] == "passed"}
    if not sweeps:
        raise ValueError("No verified filters to display.")
    data = json.dumps(sweeps, allow_nan=False).replace("<", r"\u003c")
    template = Path(__file__).with_name("wdf_view.html").read_text()
    with path.open("x", encoding="utf-8") as output:
        output.write(template.replace("__SWEEPS__", data))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--header", type=Path, help="Optional pinned chowdsp_wdf single header")
    parser.add_argument("circuit", nargs="?", type=Path, help="Default to all bundled netlists.")
    parser.add_argument("--html", type=Path, help="New standalone file for inspecting verified sweeps")
    args = parser.parse_args()
    header = args.header.read_bytes() if args.header else None
    paths = [args.circuit] if args.circuit else sorted((ROOT / "examples").glob("*.cir"))
    cases = {}
    for path in paths:
        try:
            cases[path.name] = measure(path, header)
        except (ValueError, OSError, RuntimeError, UnverifiedBlock, subprocess.SubprocessError) as exc:
            cases[path.name] = {"status": "failed", "reason": str(exc)}
    statuses = [case["status"] for case in cases.values()]
    print(json.dumps({"hardware": "not_run", "cases": cases}, indent=2, allow_nan=False))
    if "passed" not in statuses or "failed" in statuses:
        return 1
    if args.html:
        try:
            write_view(args.html, cases)
        except OSError as exc:
            parser.error(str(exc))
    return 0


if __name__ == "__main__":
    sys.exit(main())
