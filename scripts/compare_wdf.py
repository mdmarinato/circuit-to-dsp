"""Compare fixed series-parallel circuits with chowdsp_wdf, compiled Vult and ngspice."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from circuit2vult.automatic import convert
from circuit2vult.validate import UnverifiedBlock
from scripts.report_rc_fidelity import (FS, IMPLEMENTATION_LIMITS, SAMPLES,
                                        digest, errors, impulse, within_implementation_limits)
from scripts.spice_decks import ac_responses

HEADER_SHA256 = "f4ed8c854314cc6943cc9c92295ab8f5117e6c7e94b3e250f3d2cf3d3967d4e6"
PORTS = {"r": "ResistorT", "c": "CapacitorT", "l": "InductorT"}
PEAK_LIMIT = 1e-9
FACTORS = (1, 2, 4)


class Unsupported(ValueError):
    """The graph cannot be represented by this experimental adapter."""


def wdf_source(graph):
    """Reduce a verified two-terminal graph, retaining an OUT-to-ground probe."""
    lines = []
    branches = {}
    probe = None

    def combine(pair, port):
        if pair in branches:
            name = f"p{len(lines)}"
            lines.append(f"auto {name} = makeParallel<double>({branches[pair]}, {port});")
            port = name
        branches[pair] = port

    for i, part in enumerate(graph["components"]):
        kind = part["kind"]
        if kind not in PORTS:
            raise Unsupported(f"Only fixed R, L and C are supported. Found {part['id']}.")
        pair = frozenset(pin["node"] for pin in part["pins"])
        if len(pair) != 2:
            raise Unsupported("Each port needs two distinct nodes.")
        # Only generated symbols and numeric values enter C++.
        name = f"b{i}"
        rate = "" if kind == "r" else ", rate"
        lines.append(f"{PORTS[kind]}<double> {name}({float(part['value'])!r}{rate});")
        if pair == {"out", "0"}:
            probe = name
        combine(pair, name)

    terminals = {"in", "0"}
    while len(branches) > 1:
        for node in sorted(set().union(*branches) - terminals):
            edges = [edge for edge in branches if node in edge]
            if len(edges) == 2:
                break
        else:
            raise Unsupported("The graph does not reduce to series and parallel branches.")
        left, right = edges
        name = f"s{len(lines)}"
        lines.append(f"auto {name} = makeSeries<double>({branches.pop(left)}, {branches.pop(right)});")
        # The series adaptor reverses polarity. Restore the same reference
        # direction at every level so a grounded leaf measures positive OUT.
        lines.append(f"auto i{name} = makeInverter<double>({name});")
        combine(left ^ right, f"i{name}")

    if frozenset(terminals) not in branches or probe is None:
        raise Unsupported("Require an IN-to-ground tree and a branch from OUT to ground.")
    root = branches[frozenset(terminals)]
    setup = "\n    ".join(lines)
    runs = "\n    ".join(f"run({FS * k}.0, {SAMPLES * k});" for k in FACTORS)
    return f"""#include <cmath>
#include <cstdio>
#include "chowdsp_wdf.h"
void run(double rate, int count) {{
    using namespace chowdsp::wdft;
    {setup}
    IdealVoltageSourceT<double, decltype({root})> source({root});
    for (int i = 0; i < count; ++i) {{
        source.setVoltage(i == 0 ? 1.0 : 0.0);
        source.incident({root}.reflected());
        {root}.incident(source.reflected());
        std::printf("%.17g\\n", voltage<double>({probe}));
    }}
}}
int main() {{
    {runs}
}}
"""


def render(folder, source):
    (folder / "probe.cpp").write_text(source)
    subprocess.run(["c++", "-std=c++17", "-O2", "probe.cpp", "-o", "probe"],
                   cwd=folder, check=True, timeout=60)
    data = subprocess.check_output(["./probe"], cwd=folder, timeout=10)
    samples = np.asarray(data.splitlines(), dtype=float)
    if samples.size != SAMPLES * sum(FACTORS) or not np.isfinite(samples).all():
        raise ValueError("Invalid WDF response.")
    indices = SAMPLES * np.cumsum(FACTORS)[:-1]
    return np.split(samples, indices)


def compare(traces, vult, deck):
    hz = np.geomspace(20, 20000, 64)
    rates = [FS * k for k in FACTORS]
    mapped = [rate / np.pi * np.tan(np.pi * hz / rate) for rate in rates]
    refs = ac_responses({"probe": deck}, np.concatenate([hz, *mapped]))["probe"]
    nominal, *targets = np.split(np.asarray(refs), 1 + len(rates))
    peak = float(np.max(np.abs(traces[0] - vult)))
    passed = peak <= PEAK_LIMIT
    measurements = {}
    for samples, rate, target in zip(traces, rates, targets, strict=True):
        response = np.exp(-2j * np.pi * hz[:, None] * np.arange(len(samples)) / rate) @ samples
        for trace in (response, target, nominal):
            if not np.isfinite(trace).all() or min(np.abs(trace)) < 1e-12:
                raise ValueError("No reliable response at one or more frequencies.")
        measured = errors(response, target)
        passed = passed and within_implementation_limits(measured)
        measurements[rate] = {
            "samples": len(samples), "vs_mapped_spice": measured,
            "vs_nominal_spice": errors(response, nominal),
            "max_abs_nominal_difference": float(max(np.abs(response - nominal))),
        }
    return {"status": "passed" if passed else "failed", "peak_vs_vult_48k": peak,
            "wdf_by_rate_hz": measurements}


def measure(path, header):
    if digest(header) != HEADER_SHA256:
        raise ValueError("Use the pinned chowdsp_wdf single header from the engine study.")
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        bundle = folder / "verified"
        report = convert(path, bundle)
        if report["status"] != "passed":
            raise ValueError("The Vult baseline failed verification.")
        case = {"input_sha256": report["input_sha256"], "vult": report["status"]}
        try:
            source = wdf_source(report["graph"])
        except Unsupported as exc:
            return dict(case, status="unsupported", reason=str(exc))
        (folder / "chowdsp_wdf.h").write_bytes(header)
        traces = render(folder, source)
        vult, _ = impulse((bundle / "Circuit.vult").read_text())
        return dict(case, **compare(traces, vult, (bundle / "circuit.cir").read_text()))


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
    print(json.dumps({"hardware": "not_run", "vult_rate_hz": FS,
                      "header_sha256": digest(header), "mapped_limits": IMPLEMENTATION_LIMITS,
                      "peak_limit": PEAK_LIMIT, "cases": cases}, indent=2, allow_nan=False))
    return 0 if "passed" in statuses and "failed" not in statuses else 1


if __name__ == "__main__":
    sys.exit(main())
