"""Check every bundled text circuit through the automatic export path."""

import argparse
from collections import Counter
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from circuit2vult.automatic import convert
from circuit2vult.validate import UnverifiedBlock


def measure(directory):
    results = {}
    with TemporaryDirectory() as tmp:
        for path in sorted(directory.glob("*.cir")):
            try:
                report = convert(path, Path(tmp) / path.stem)
                results[path.name] = {key: report[key] for key in (
                    "status", "analysis", "input_sha256", "measurement"
                )}
            except (UnverifiedBlock, ValueError, OSError) as exc:
                results[path.name] = {"status": "unverified", "reason": str(exc)}
    counts = Counter(case["status"] for case in results.values())
    passed = bool(results) and counts["passed"] == len(results)
    return {"passed": passed, "total": len(results), "counts": dict(counts),
            "hardware": "not_run", "cases": results}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    report = measure(ROOT / "examples")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    for name, case in report["cases"].items():
        print(name, case["status"], case.get("analysis") or case["reason"])
    print(f"{report['counts'].get('passed', 0)}/{report['total']} netlists passed")
    sys.exit(0 if report["passed"] else 1)
