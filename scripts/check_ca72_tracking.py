"""Replay the historical CA-72 VCO1 tracking grid using its original range taps."""

import argparse
import json
from pathlib import Path

from scripts.check_ca72_r8_reference import (
    HISTORICAL_PIN, MAX_ERROR_CENTS, TRACKING, cents, native,
    pinned_libraries, simulator_module, tracking_points,
)

OCTAVES = {"Lo": 9, "R32": 4, "R16": 3, "R8": 2, "R4": 1, "R2": 0}
GRID = {(name, key) for name in OCTAVES for key in range(0, 43, 3)}
MAX_CURRENT_ERROR = 0.001


def passed(rows):
    return (len(rows) == len(GRID)
            and {(r["range"], r["key"]) for r in rows} == GRID
            and all(abs(r["error_cents"]) <= MAX_ERROR_CENTS
                    and abs(r["current_relative_error"]) <= MAX_CURRENT_ERROR
                    for r in rows))


def run(root, module):
    poly = simulator_module(module)
    libraries = pinned_libraries(root, HISTORICAL_PIN)
    rows = []
    for ref in tracking_points(root):
        obs = native(libraries, ref["kbd_volts"], poly, historical=True,
                     historical_resistor=True, publisher_hold=True, octaves=OCTAVES[ref["range"]])
        rows.append({**ref, **obs, "publisher_hz": ref["hz"],
                     "error_cents": cents(obs["hz"], ref["hz"]),
                     "current_relative_error": obs["i_exp_a"] / ref["i_exp"] - 1})
    return {"scope": "historical electrical simulation only", "tracking_sha256": TRACKING,
            "rows": rows, "passed": passed(rows)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", type=Path)
    parser.add_argument("module", type=Path)
    args = parser.parse_args()
    report = run(args.data, args.module)
    print(json.dumps(report, indent=2, allow_nan=False))
    raise SystemExit(0 if report["passed"] else 1)
