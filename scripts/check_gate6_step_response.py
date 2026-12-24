"""Compare one normalized rising-step CSV with a locked local RC netlist."""

import argparse
import csv
from hashlib import sha256
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from circuit2dsp.circuit_graph import parse_netlist
from circuit2vult.automatic import convert
from scripts.inspect_gate6_scope_csv import read_scope_capture
from scripts.inspect_gate6_scope_step import inspect_capture
from scripts.report_rc_fidelity import FS, render_filter

LIMIT = .03
NETLIST_LIMIT = 16_384


def compare(path, netlist, expected_digest):
    with netlist.open("rb") as f:
        data = f.read(NETLIST_LIMIT + 1)
    if not 0 < len(data) <= NETLIST_LIMIT:
        raise ValueError("Expected a small, nonempty locked RC netlist.")
    digest = sha256(data).hexdigest()
    if digest != expected_digest:
        raise ValueError("Netlist does not match the independently locked SHA-256.")
    graph = parse_netlist(data.decode("utf-8"))
    edges = sorted((part["kind"], sorted(pin["node"] for pin in part["pins"]))
                   for part in graph["components"])
    if edges != [("c", ["0", "out"]), ("r", ["0", "out"]), ("r", ["in", "out"])]:
        raise ValueError("Expected the declared three-component loaded RC topology.")
    capture = read_scope_capture(path)
    metrics = inspect_capture(capture)
    _, time, vin, vout, _, _ = capture
    t = time - metrics["in_step_midpoint_s"]
    indices = np.arange(math.ceil(t[0] * FS), 49)
    grid = indices / FS
    target = (indices >= -12)
    observed = np.interp(grid, t, vout)
    input_baseline = metrics["in_plateau_v"][0]
    output_baseline = metrics["out_plateau_v"][0]
    stimulus = np.interp(grid, t, vin) - input_baseline
    with TemporaryDirectory() as tmp:
        source = Path(tmp) / "locked.cir"
        dest = Path(tmp) / "generated"
        source.write_bytes(data)
        conversion = convert(source, dest)
        if conversion.get("status") != "passed" or conversion.get("input_sha256") != digest:
            raise ValueError("Locked netlist did not produce a verified bundle.")
        # Use the compiler's production numeric entry point, not fitted coefficients.
        values, js_digest = render_filter((dest / "Circuit.vult").read_text(), stimulus)

    output_step = metrics["out_plateau_v"][1] - output_baseline
    residual = values[target] + output_baseline - observed[target]
    rms_error = float(np.sqrt(np.mean(residual ** 2)) / output_step)
    if not math.isfinite(rms_error):
        raise ValueError("Nonfinite reconstruction error.")
    return {
        "scope": "step_reconstruction_metric_only",
        "acceptance": "not_assessed",
        "netlist_sha256": digest,
        "compiled_js_sha256": js_digest,
        "sample_rate_hz": FS,
        "compared_samples": int(np.count_nonzero(target)),
        "comparison_window_s": [-.00025, .001],
        "normalized_rms_error": rms_error,
        "within_numeric_limit": rms_error <= LIMIT,
        "numeric_limit": LIMIT,
        "capture": metrics,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--netlist", type=Path, required=True)
    parser.add_argument("--expected-netlist-sha256", required=True)
    args = parser.parse_args()
    try:
        print(json.dumps(compare(args.csv, args.netlist, args.expected_netlist_sha256),
                         indent=2, allow_nan=False))
    except (OSError, ValueError, csv.Error) as error:
        parser.exit(1, f"Comparison rejected: {error}\n")


if __name__ == "__main__":
    main()
