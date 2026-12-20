"""Derive analog transfer functions for the nine fixed passive examples with Lcapy."""

import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from circuit2dsp.circuit_graph import to_netlist
from circuit2dsp.converter import analyze_graph
from circuit2vult.automatic import read_components, value
from scripts.report_rc_fidelity import (FS, IMPLEMENTATION_LIMITS, SAMPLES, digest, errors,
                                        impulse, within_implementation_limits)
from scripts.spice_decks import ac_responses

EXAMPLES = ("bridge_rc", "loaded_rc", "loaded_rl", "parallel_resonator", "rc_high_pass",
            "rc_low_pass", "series_rlc", "series_rlc_band_pass", "series_rlc_high_pass")
HZ = np.geomspace(20, 20000, 64)
MAPPED = FS / np.pi * np.tan(np.pi * HZ / FS)


def symbolic_deck(graph):
    """Give Lcapy only generated identifiers, numeric nodes and exact SI fractions."""
    nodes = {"0": 0, "in": 1, "out": 2}
    if not nodes.keys() <= set(graph["nodes"]):
        raise ValueError("IN, OUT and ground are required.")
    lines = []
    for index, part in enumerate(graph["components"], 1):
        kind = part["kind"]
        if kind not in {"r", "l", "c"}:
            raise ValueError("Only fixed RLC components are supported.")
        a, b = (nodes.setdefault(pin["node"], len(nodes)) for pin in part["pins"])
        lines.append(f"{kind.upper()}{index} {a} {b} {value(part)}")
    return "\n".join(lines)


def transfer(graph):
    import lcapy
    import sympy

    circuit = lcapy.Circuit(symbolic_deck(graph))
    expression = sympy.cancel(circuit.transfer("1", "0", "2", "0").expr)
    s = 2j * np.pi * np.concatenate((HZ, MAPPED))

    def evaluate(polynomial):
        coefficients = sympy.Poly(polynomial, lcapy.s.expr, domain="QQ").all_coeffs()
        return np.polyval(np.asarray(coefficients, dtype=float), s)

    numerator, denominator = expression.as_numer_denom()
    response = evaluate(numerator) / evaluate(denominator)
    nominal, mapped = np.split(response, 2)
    return str(expression), nominal, mapped


def compare(actual, expected):
    for trace in (actual, expected):
        if trace.shape != HZ.shape or not np.isfinite(trace).all() or np.min(np.abs(trace)) < 1e-12:
            raise ValueError("Missing or unreliable response at one or more frequencies.")
    metrics = errors(actual, expected)
    if not all(np.isfinite(v) for v in metrics.values()):
        raise ValueError("Nonfinite comparison.")
    return dict(metrics, passed=within_implementation_limits(metrics))


def compiled(graph, input_hash, mapped):
    source = analyze_graph(graph, input_hash)["source"]
    samples, kernel_hash = impulse(source)
    response = np.exp(-2j * np.pi * HZ[:, None] * np.arange(SAMPLES) / FS) @ samples
    return dict(compare(response, mapped), vult_sha256=digest(source.encode()),
                compiled_js_sha256=kernel_hash)


def measure(data, *, control=False):
    graph = read_components(data)
    expression, nominal, mapped = transfer(graph)
    spice = ac_responses({"out": to_netlist(graph)}, HZ)["out"]
    analog = compare(np.asarray(spice), nominal)
    digital = compiled(graph, digest(data), mapped)
    result = {"input_sha256": digest(data), "transfer_s": expression,
              "ngspice_vs_nominal": analog, "vult_vs_mapped": digital}
    passed = analog["passed"] and digital["passed"]
    if control:
        # Change only the DSP model. Keep the original bridge transfer as the target.
        changed = data.replace(b"C1 a out 47nF", b"C1 a out 47.47nF")
        if changed == data:
            raise ValueError("Cannot locate bridge C1 for the 1% control.")
        mutation = compiled(read_components(changed), digest(changed), mapped)
        result["bridge_c1_plus_1_percent"] = mutation
        passed = passed and not mutation["passed"]
    return dict(result, status="passed" if passed else "failed")


def report(directory):
    cases = {}
    for name in EXAMPLES:
        path = directory / f"{name}.cir"
        try:
            cases[path.name] = measure(path.read_bytes(), control=name == "bridge_rc")
        except Exception as exc:
            # Preserve the other measurements if a solver or optional import fails.
            cases[path.name] = {"status": "unverified", "reason": str(exc)}
    return {"passed": bool(cases) and all(c["status"] == "passed" for c in cases.values()),
            "hardware": "not_run", "sample_rate_hz": FS, "impulse_samples": SAMPLES,
            "nominal_hz": HZ.tolist(), "mapped_hz": MAPPED.tolist(),
            "limits": IMPLEMENTATION_LIMITS, "cases": cases}


if __name__ == "__main__":
    result = report(ROOT / "examples")
    print(json.dumps(result, indent=2, allow_nan=False))
    sys.exit(0 if result["passed"] else 1)
