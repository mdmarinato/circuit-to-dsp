"""Compare CA-72 startup operating points without running a transient."""

import argparse
import json
from pathlib import Path

from scripts.check_ca72_r8_reference import (
    HISTORICAL_PIN, TRACKING, native, pinned_libraries, simulator_module, tracking_points,
)
from scripts.check_ca72_tracking import GRID, MAX_CURRENT_ERROR, OCTAVES


def classify(obs, resistance):
    # Positive hold current flows from ramp to the bench's -2 V source.
    drop = obs["ramp_v"] + 2
    if abs(drop - resistance * obs["hold_a"]) > 1e-8:
        raise ValueError("Hold voltage and switch current disagree.")
    if abs(obs["q10_a"] + obs["hold_a"] + obs["i_exp_a"]) > 1e-9:
        raise ValueError("Ramp current balance failed.")
    if abs(drop) < .001 and abs(obs["q10_a"]) < 1e-6:
        return "held"
    if drop > .1 and obs["q10_a"] < -.1:
        return "reset_conducting"
    raise ValueError("Unclassified startup state.")


def summarize(rows):
    if len(rows) != len(GRID) or {(r["range"], r["key"]) for r in rows} != GRID:
        raise ValueError("Incomplete tracking grid.")
    matches = [r for r in rows if abs(r["relative_error"]) <= MAX_CURRENT_ERROR]
    return {"current_matches": len(matches),
            "held": sum(r["state"] == "held" for r in rows),
            "held_matches": sum(r["state"] == "held" for r in matches),
            "peak_relative_error": max(abs(r["relative_error"]) for r in rows)}


def run(root, module):
    poly = simulator_module(module)
    libraries = pinned_libraries(root, HISTORICAL_PIN)
    points = tracking_points(root)
    cases = {}
    for name, original, hint in (("published", True, False), ("one_ohm", False, False),
                                 ("one_ohm_nodeset", False, True)):
        rows = []
        resistance = .001 if original else 1.
        for ref in points:
            obs = native(libraries, ref["kbd_volts"], poly, historical=True,
                         historical_resistor=True, publisher_hold=original, op_only=True,
                         reset_hint=hint, octaves=OCTAVES[ref["range"]])
            rows.append({**obs, "range": ref["range"], "key": ref["key"],
                         "state": classify(obs, resistance), "reference_a": ref["i_exp"],
                         "relative_error": obs["i_exp_a"] / ref["i_exp"] - 1})
        cases[name] = {"resistance_ohm": resistance, "summary": summarize(rows), "rows": rows}
    baseline = cases["one_ohm"]["rows"]
    hinted = cases["one_ohm_nodeset"]["rows"]
    changed = [{"range": a["range"], "key": a["key"]}
               for a, b in zip(baseline, hinted, strict=True) if a["state"] != b["state"]]
    return {"scope": "DC diagnostics only", "tracking_sha256": TRACKING,
            "current_limit": MAX_CURRENT_ERROR, "changed_states": changed, "cases": cases,
            "published_hold_matches": cases["published"]["summary"]["held_matches"] == len(GRID)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", type=Path)
    parser.add_argument("module", type=Path)
    args = parser.parse_args()
    report = run(args.data, args.module)
    print(json.dumps(report, indent=2, allow_nan=False))
    raise SystemExit(0 if report["published_hold_matches"] else 1)
