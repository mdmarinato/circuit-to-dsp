"""Long passive RC terminal diagnostic; preserve every original trace prefix."""
import json
import subprocess

import numpy as np

from circuit2vult.vultgen.linear_kernel import reduce_independent_storage
from scripts import check_mna_active_nonimpulse as nonimpulse
from scripts import check_mna_ordered_rc as rc
from scripts.check_mna_native_render import series_nonimpulse_stimulus

ORIGINAL_SAMPLES = 4096
DIAGNOSTIC_SAMPLES = 16384
EXPECTED_ORIGINAL = {
    "grounded": "passed",
    "grounded_asym": "incomplete",
    "mixed": "passed",
    "mixed_reverse": "incomplete",
}
POPULATION = tuple(case for case in rc.POPULATION if case.name in EXPECTED_ORIGINAL)


def stimulus():
    original = series_nonimpulse_stimulus()
    if len(original) != ORIGINAL_SAMPLES:
        raise ValueError("Original RC diagnostic stimulus changed.")
    return np.pad(original, (0, DIAGNOSTIC_SAMPLES-ORIGINAL_SAMPLES))


def verify_prefix(original, extended):
    """Reconcile actual independently rendered sample prefixes and source identities."""
    if (original["name"] != extended["name"]
            or original["status"] != EXPECTED_ORIGINAL[original["name"]]
            or original["samples"] != ORIGINAL_SAMPLES
            or extended["samples"] != DIAGNOSTIC_SAMPLES
            or original["input_sha256"] != extended["diagnostic_input_prefix_sha256"]
            or original["rate"] != extended["rate"]
            or original["netlist_sha256"] != extended["netlist_sha256"]
            or set(original["probes"]) != set(extended["probes"])
            or len(original["probes"]) != 5):
        raise ValueError("Original RC diagnostic population, input or probe identity changed.")
    for name, first in original["probes"].items():
        last = extended["probes"][name]
        prefix = last["diagnostic_prefix"]
        if (prefix["samples"] != ORIGINAL_SAMPLES
                or any(first[key] != last[key] for key in (
                    "unit", "source_sha256", "ordinary_source_sha256", "ordinary_js_sha256",
                    "ordered_js_sha256", "native_identity", "native_limit"))
                or prefix["reference_sha256"] != first["ordered_reference"]["right_sha256"]
                or prefix["ordinary_js_sha256"] != first["ordinary_reference"]["left_sha256"]
                or prefix["ordered_js_sha256"] != first["ordered_reference"]["left_sha256"]
                or prefix["native_sha256"] != first["native_waveform"]["right_sha256"]):
            raise ValueError(f"Original RC trace prefix or compiled identity differs: {name}.")
    return len(original["probes"])


def evaluate(case):
    # Retain the previous raw graph-dependent storage admission guard.
    reduce_independent_storage(rc.active.build(case), "out")
    original = nonimpulse.evaluate(case)
    extended = nonimpulse.evaluate(case, values=stimulus(), prefix_samples=ORIGINAL_SAMPLES)
    count = verify_prefix(original, extended)
    return {"name": case.name, "status": "measured", "prefixes_verified": count,
            "original": original, "extended_diagnostic": extended}


def run():
    rows = []
    for case in POPULATION:
        try:
            rows.append(evaluate(case))
        except (ValueError, OSError, RuntimeError, KeyError, TypeError,
                subprocess.SubprocessError, np.linalg.LinAlgError) as exc:
            rows.append({"name": case.name, "status": "blocked", "reason": str(exc)})
    return {"scope": "extended passive RC nonimpulse diagnostic only; original gate unchanged",
            "original_samples": ORIGINAL_SAMPLES, "diagnostic_samples": DIAGNOSTIC_SAMPLES,
            "population": len(rows),
            "status": "measured" if len(rows) == 4 and all(row["status"] == "measured" for row in rows) else "incomplete",
            "cases": rows}


def main():
    report = run()
    print(json.dumps(report, indent=2, allow_nan=False))
    raise SystemExit(0 if report["status"] == "measured" else 1)


if __name__ == "__main__":
    main()
