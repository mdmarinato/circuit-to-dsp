"""Opt-in offline MNA/checked-CLI cross-audit for bounded passive R/C and explicit R/L/C decks."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import numpy as np

from circuit2dsp.circuit_graph import to_netlist
from circuit2dsp.kicad_spice import read_uploaded_netlist
from circuit2vult.automatic import convert
from circuit2vult.vultgen.linear import LinearCircuitToVult
from circuit2vult.vultgen.linear_kernel import (reduce_independent_capacitors,
                                               reduce_independent_storage)
from scripts.report_rc_fidelity import render_filter
from scripts.spice_decks import ac_responses

FS = 48000
SAMPLES = 8192
HZ = np.array([20., 100., 500., 1000., 4000., 12000., 20000.])
ATOL, RTOL = 2e-8, 1e-7
SCOPE = "offline R/C graph implementation cross-audit; not extraction, hardware or DAW evidence"
RLC_SCOPE = "offline ideal R/L/C graph implementation cross-audit; not extraction, hardware or DAW evidence"
CURRENT_ATOL = 2e-10


def checked_model(data):
    return _checked_model(data, rlc=False)


def checked_rlc_model(data):
    return _checked_model(data, rlc=True)


def _checked_model(data, *, rlc):
    if len(data) > 65536:
        raise ValueError("Use a text R/C deck up to 64 KiB.")
    graph = read_uploaded_netlist(data)
    parts, nodes = graph["components"], graph["nodes"]
    allowed = {"r", "c", "l"} if rlc else {"r", "c"}
    storage = [p for p in parts if p["kind"] in {"c", "l"}]
    if (not 1 <= len(storage) <= 2 or len(parts) > 12 or len(nodes) > 10
            or not {"in", "out", "0"} <= set(nodes)
            or any(p["kind"] not in allowed for p in parts)
            or any(not n.isascii() or not n.isalnum() for n in nodes)
            or (rlc and not any(p["kind"] == "l" for p in parts))):
        if rlc:
            raise ValueError("RLC audit requires 1–2 storage elements with at least one inductor, "
                             "fixed R/L/C only, at most 12 parts, 10 simple nodes, and IN/OUT/ground.")
        raise ValueError("Audit requires a bounded R/C graph: 1–2 capacitors, at most 12 parts, "
                         "10 simple nodes, and IN/OUT/ground.")
    circuit = LinearCircuitToVult()
    circuit.add_vsource("VIN", "in", "0")
    for part in parts:
        a, b = (pin["node"] for pin in part["pins"])
        add = {"r": circuit.add_resistor, "c": circuit.add_capacitor,
               "l": circuit.add_inductor}[part["kind"]]
        add(part["id"], a, b, part["value"])
    model = circuit.build_mna()
    # Fail before the checked CLI if the independent branch scope is invalid.
    reducer = reduce_independent_storage if rlc else reduce_independent_capacitors
    reducer(model, "out")
    return graph, model


def compare(actual, reference, *, current=False):
    if actual.shape != reference.shape or not np.isfinite(actual).all() or not np.isfinite(reference).all():
        raise ValueError("Incomplete or nonfinite response cannot qualify.")
    key = "peak_abs_error_a_per_v" if current else "peak_abs_error_v_per_v"
    return {key: float(np.max(abs(actual-reference))),
            "passed": bool(np.allclose(actual, reference,
                                      atol=CURRENT_ATOL if current else ATOL, rtol=RTOL))}


def run(data):
    return _run(data, rlc=False)


def run_rlc(data):
    """Explicit standalone inductive audit; does not widen --mna-audit."""
    return _run(data, rlc=True)


def _run(data, *, rlc):
    graph, model = checked_rlc_model(data) if rlc else checked_model(data)
    scope = RLC_SCOPE if rlc else SCOPE
    deck = to_netlist(graph)
    with TemporaryDirectory(prefix="c2d-mna-cross-audit-") as tmp:
        path, out = Path(tmp)/"input.cir", Path(tmp)/"verified"
        path.write_bytes(data)
        cli = convert(path, out)
        if cli["status"] != "passed":
            return {"scope": scope, "status": "blocked",
                    "reason": "Existing CLI did not pass its export gate."}
        if (out/"circuit.cir").read_text() != deck or cli["input_sha256"] != sha256(data).hexdigest():
            raise ValueError("Checked CLI graph or source identity differs from the audit input.")
        product = (out/"Circuit.vult").read_text()

    return _compare_product(data, graph, model, product, rlc=rlc)


def compare_checked_product(data, graph, product, *, rlc=False):
    """Cross-audit the exact already-checked CLI source before publication.

    This function does not call automatic.convert and cannot replace its
    existing export gate. Re-derive the bounded text graph independently
    before compiling the product and experimental kernels.
    """
    audited_graph, model = checked_rlc_model(data) if rlc else checked_model(data)
    if to_netlist(audited_graph) != to_netlist(graph):
        raise ValueError("Checked CLI graph differs from the audit input.")
    return _compare_product(data, audited_graph, model, product, rlc=rlc)


def _compare_product(data, graph, model, product, *, rlc=False):
    deck = to_netlist(graph)
    nodes = [n for n in graph["nodes"] if n != "0"]
    currents = [branch.name for branch in model.inductor_branches] if rlc else []
    reducer = reduce_independent_storage if rlc else reduce_independent_capacitors
    stimulus = np.zeros(SAMPLES)
    stimulus[0] = 1.
    mapped = FS/np.pi*np.tan(np.pi*HZ/FS)
    basis = np.exp(-2j*np.pi*HZ[:,None]*np.arange(SAMPLES)/FS)
    raw = np.array(ac_responses({"owned": deck}, mapped, probes=nodes,
                                current_probes=currents)["owned"])
    if raw.shape != (len(HZ), len(nodes)+len(currents)):
        raise ValueError("Incomplete ngspice node or current probes.")
    native = {name: raw[:,i] for i,name in enumerate(nodes)}
    native_current = {name: raw[:,len(nodes)+i] for i,name in enumerate(currents)}
    native["0"] = np.zeros(len(HZ), dtype=complex)

    def render(source):
        audio, digest = render_filter(source, stimulus)
        if abs(audio[-1]) > 1e-10:
            raise ValueError("Unsettled impulse; the fixed analysis window is incomplete.")
        return audio, digest

    probes = {}
    output_audio = None
    for name in nodes:
        if name == "in":
            continue
        kernel = reducer(model, name)
        audio, digest = render(kernel.source())
        probes[f"node:{name}"] = {**compare(basis@audio, native[name]), "compiled_js_sha256": digest}
        if name == "out":
            output_audio = audio
    for branch in model.capacitor_branches:
        kernel = reducer(model, branch.name, probe="capacitor")
        audio, digest = render(kernel.source())
        # The original node map may contain a ground alias. Use actual
        # graph nodes (including canonical ground) for reference labels.
        names = {model.node_map[name]: name for name in graph["nodes"]}
        positive, negative = names[branch.positive], names[branch.negative]
        expected = native[positive]-native[negative]
        probes[f"capacitor:{branch.name}"] = {
            **compare(basis@audio, expected), "compiled_js_sha256": digest,
            "positive": positive, "negative": negative,
        }
    for branch in model.inductor_branches if rlc else ():
        kernel = reducer(model, branch.name, probe="inductor")
        audio, digest = render(kernel.source())
        names = {model.node_map[name]: name for name in graph["nodes"]}
        probes[f"inductor:{branch.name}"] = {
            **compare(basis@audio, native_current[branch.name], current=True),
            "compiled_js_sha256": digest, "positive": names[branch.positive],
            "negative": names[branch.negative],
        }
    product_audio, product_js = render(product)
    product_match = compare(basis@product_audio, native["out"])
    waveform_error = float(np.max(abs(product_audio-output_audio)))
    passed = (all(p["passed"] for p in probes.values()) and product_match["passed"]
              and waveform_error <= 1e-10)
    return {
        "scope": RLC_SCOPE if rlc else SCOPE, "status": "passed" if passed else "failed",
        "input_sha256": sha256(data).hexdigest(), "netlist_sha256": sha256(deck.encode()).hexdigest(),
        "sample_rate_hz": FS, "impulse_samples": SAMPLES, "frequencies_hz": HZ.tolist(),
        "mapped_hz": mapped.tolist(), "limits": {"absolute_v_per_v": ATOL, "relative": RTOL,
                   "product_waveform_abs_v": 1e-10,
                   **({"absolute_a_per_v": CURRENT_ATOL} if rlc else {})},
        "probes": probes,
        "product_source_sha256": sha256(product.encode()).hexdigest(),
        "product": {**product_match, "compiled_js_sha256": product_js,
                    "waveform_delta_v": waveform_error},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("netlist", type=Path, help="Read-only bounded R/C text netlist (R/L/C with --rlc).")
    parser.add_argument("--rlc", action="store_true",
                        help="Explicit standalone bounded inductive R/L/C audit (not the product export gate)")
    args = parser.parse_args()
    try:
        with args.netlist.open("rb") as source:
            report = (run_rlc if args.rlc else run)(source.read(65537))
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        report = {"scope": RLC_SCOPE if args.rlc else SCOPE, "status": "blocked", "reason": str(exc)}
    print(json.dumps(report, indent=2, allow_nan=False))
    raise SystemExit(0 if report["status"] == "passed" else 1)


if __name__ == "__main__":
    main()
