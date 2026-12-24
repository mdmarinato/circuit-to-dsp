"""Run a bounded diagnostic selection, never the full qualification gate."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from time import perf_counter
import unittest

ROOT = Path(__file__).resolve().parents[1]
UNIT_FRONTS = {
    "kicad": (
        "test_kicad_import",
        "test_kicad_passive_boundary",
        "test_kicad_values_upload",
        "test_kicad_port_upload",
        "test_http_kicad.HttpKiCadTest.test_supported_upload_reports_same_bytes_and_loadable_graph",
        "test_http_kicad.HttpKiCadTest.test_malformed_scalars_stay_topology_only_on_both_mounts",
    ),
    "numeric": ("test_drive_adaa_2x_edges", "test_drive_adaa_2x_stream_finite", "test_diodes"),
}


def run_units(names, *, loader=None, runner=None):
    loader = unittest.TestLoader() if loader is None else loader
    suite = unittest.TestSuite()
    for name in names:
        group = loader.loadTestsFromName(name)
        if loader.errors or not group.countTestCases():
            raise ValueError(f"Could not select {name}: " + ("; ".join(loader.errors) or "no tests"))
        suite.addTests(group)
    count = suite.countTestCases()
    if not count:
        raise ValueError("No focused tests selected.")
    runner = unittest.TextTestRunner(verbosity=1) if runner is None else runner
    result = runner.run(suite)
    passed = (result.wasSuccessful() and result.testsRun == count and not result.skipped
              and not result.expectedFailures)
    return {"selected": count, "run": result.testsRun, "skipped": len(result.skipped),
            "expected_failures": len(result.expectedFailures),
            "status": "passed" if passed else "failed"}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("front", choices=(*UNIT_FRONTS, "docs"))
    args = parser.parse_args(argv)
    start = perf_counter()
    try:
        if args.front == "docs":
            code = subprocess.run([sys.executable, ROOT / ".github/check-references.py"],
                                  cwd=ROOT, stdout=sys.stderr).returncode
            result = {"command_exit": code, "status": "passed" if code == 0 else "failed"}
        else:
            sys.path[:0] = [str(ROOT), str(ROOT / "tests")]
            result = run_units(UNIT_FRONTS[args.front])
    except (ValueError, OSError) as exc:
        result = {"status": "failed", "reason": str(exc)}
    print(json.dumps({"scope": "focused_only", "front": args.front,
                      "elapsed_seconds": round(perf_counter() - start, 3), **result}))
    return 0 if result["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
