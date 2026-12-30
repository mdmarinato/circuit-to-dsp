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
                                               reduce_independent_storage, balance_lc_kernel)
from scripts.report_rc_fidelity import render_filter
from scripts.check_mna_native_render import render_native, series_nonimpulse_stimulus
from scripts.mna_waveform_receipt import SCHEMA,waveform_sha,peak_witness
from scripts.spice_decks import ac_responses

FS = 48000
SAMPLES = 8192
HZ = np.array([20., 100., 500., 1000., 4000., 12000., 20000.])
ATOL, RTOL = 2e-8, 1e-7
SCOPE = "offline R/C graph implementation cross-audit; not extraction, hardware or DAW evidence"
RLC_SCOPE = "offline ideal R/L/C graph implementation cross-audit; not extraction, hardware or DAW evidence"
CURRENT_ATOL = 2e-10
NATIVE_VOLTAGE_ATOL, NATIVE_CURRENT_ATOL = 2e-6, 2e-8
NATIVE_RTOL = 1e-6
NATIVE_WAVEFORM_V, NATIVE_WAVEFORM_A = 1e-7, 1e-9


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


def run_native(data, *, rlc=False):
    """Explicit standalone JS and compiled native C++ probe audit."""
    return _run(data, rlc=rlc, native_float=True)


def _run(data, *, rlc, native_float=False):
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

    return _compare_product(data, graph, model, product, rlc=rlc, native_float=native_float)


def compare_checked_product(data, graph, product, *, rlc=False, native_float=False):
    """Cross-audit the exact already-checked CLI source before publication.

    This function does not call automatic.convert and cannot replace its
    existing export gate. Re-derive the bounded text graph independently
    before compiling the product and experimental kernels.
    """
    audited_graph, model = checked_rlc_model(data) if rlc else checked_model(data)
    if to_netlist(audited_graph) != to_netlist(graph):
        raise ValueError("Checked CLI graph differs from the audit input.")
    return _compare_product(data, audited_graph, model, product, rlc=rlc, native_float=native_float)


def _compare_product(data, graph, model, product, *, rlc=False, native_float=False,
                     scope_override=None):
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

    def render(source, reference, *, current=False):
        audio,digest=render_filter(source,stimulus)
        if abs(audio[-1])>1e-10:
            raise ValueError("Unsettled impulse; the fixed analysis window is incomplete.")
        actual_js=basis@audio
        # Preserve the exact complex reference and measured values behind
        # each per-frequency relative/absolute decision. Their ordering is
        # bound to the enclosing frequencies_hz/mapped_hz grids.
        pairs=lambda v:[[float(x.real),float(x.imag)] for x in v]
        points={"unit":"A/V" if current else "V/V","reference_re_im":pairs(reference),
                "js_re_im":pairs(actual_js)}
        measurement={**compare(actual_js,reference,current=current),"compiled_js_sha256":digest,
                     "source_sha256":sha256(source.encode()).hexdigest(),"frequency_points":points,
                     "impulse_js_sha256":waveform_sha(audio)}
        cpp=None
        if native_float:
            cpp,identity=render_native(source,stimulus)
            if abs(cpp[-1])>1e-8:
                raise ValueError("Unsettled native float32 impulse.")
            actual=basis@cpp
            if not np.isfinite(actual).all():
                raise ValueError("Nonfinite native probe response.")
            key="peak_abs_error_a_per_v" if current else "peak_abs_error_v_per_v"
            waveform=float(np.max(abs(cpp-audio)))
            limit=NATIVE_WAVEFORM_A if current else NATIVE_WAVEFORM_V
            native_ok=bool(np.allclose(actual,reference,
                                       atol=NATIVE_CURRENT_ATOL if current else NATIVE_VOLTAGE_ATOL,
                                       rtol=NATIVE_RTOL)) and waveform<=limit
            points["native_re_im"]=pairs(actual)
            measurement["native_float32"]={**identity,key:float(np.max(abs(actual-reference))),
                                           "waveform_delta_a_per_v" if current else "waveform_delta_v":waveform,
                                           "impulse_native_sha256":waveform_sha(cpp),
                                           "waveform_witness":peak_witness(cpp,audio,unit="A/V" if current else "V"),
                                           "passed":native_ok}
            measurement["passed"]=measurement["passed"] and native_ok
        return audio,cpp,measurement

    probes = {}
    output_audio = output_cpp = None
    for name in nodes:
        if name == "in":
            continue
        kernel = reducer(model, name)
        audio,cpp,measurement=render(kernel.source(),native[name])
        probes[f"node:{name}"] = measurement
        if name == "out":
            output_audio,output_cpp=audio,cpp
    names = {model.node_map[name]: name for name in graph["nodes"]}
    for branch in model.capacitor_branches:
        kernel = reducer(model, branch.name, probe="capacitor")
        positive,negative=names[branch.positive],names[branch.negative]
        _,_,measurement=render(kernel.source(),native[positive]-native[negative])
        probes[f"capacitor:{branch.name}"] = {
            **measurement,"positive":positive,"negative":negative,
        }
    for branch in model.inductor_branches if rlc else ():
        kernel = reducer(model, branch.name, probe="inductor")
        _,_,measurement=render(kernel.source(),native_current[branch.name],current=True)
        probes[f"inductor:{branch.name}"] = {
            **measurement,"positive":names[branch.positive],"negative":names[branch.negative],
        }
    product_audio,product_cpp,product_match=render(product,native["out"])
    waveform_error=float(np.max(abs(product_audio-output_audio)))
    product_match["waveform_delta_v"]=waveform_error
    product_match["product_waveform_witness"]=peak_witness(product_audio,output_audio,unit="V")
    if native_float:
        native_delta=float(np.max(abs(product_cpp-output_cpp)))
        product_match["native_product_delta_v"]=native_delta
        product_match["native_product_witness"]=peak_witness(product_cpp,output_cpp,unit="V")
        product_match["passed"]=product_match["passed"] and native_delta<=NATIVE_WAVEFORM_V
    passed = (all(p["passed"] for p in probes.values()) and product_match["passed"]
              and waveform_error <= 1e-10)
    return {
        "frequency_points_schema":"complex-pairs-v1",
        "waveform_witness_schema":SCHEMA,"impulse_stimulus_sha256":waveform_sha(stimulus),
        "scope": scope_override or (RLC_SCOPE if rlc else SCOPE), "status": "passed" if passed else "failed",
        "input_sha256": sha256(data).hexdigest(), "netlist_sha256": sha256(deck.encode()).hexdigest(),
        "sample_rate_hz": FS, "impulse_samples": SAMPLES, "frequencies_hz": HZ.tolist(),
        "mapped_hz": mapped.tolist(), "limits": {"absolute_v_per_v": ATOL, "relative": RTOL,
                   "product_waveform_abs_v": 1e-10,
                   **({"absolute_a_per_v": CURRENT_ATOL} if rlc else {})},
        "probes": probes,
        "product_source_sha256": sha256(product.encode()).hexdigest(),
        "product": product_match,
        **({"native_float32_limits":{
            "absolute_v_per_v":NATIVE_VOLTAGE_ATOL,"absolute_a_per_v":NATIVE_CURRENT_ATOL,
            "relative":NATIVE_RTOL,"waveform_abs_v":NATIVE_WAVEFORM_V,
            "waveform_abs_a_per_v":NATIVE_WAVEFORM_A}} if native_float else {}),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("netlist", type=Path, help="Read-only bounded R/C text netlist (R/L/C with --rlc).")
    parser.add_argument("--rlc", action="store_true",
                        help="Explicit standalone bounded inductive R/L/C audit (not the product export gate)")
    parser.add_argument("--native",action="store_true",
                        help="Also compile and check all probes in a standalone native float32 host")
    args = parser.parse_args()
    try:
        with args.netlist.open("rb") as source:
            data=source.read(65537)
        report=run_native(data,rlc=args.rlc) if args.native else (run_rlc if args.rlc else run)(data)
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        report = {"scope": RLC_SCOPE if args.rlc else SCOPE, "status": "blocked", "reason": str(exc)}
    print(json.dumps(report, indent=2, allow_nan=False))
    raise SystemExit(0 if report["status"] == "passed" else 1)



def series_rlc_candidate(data, graph, original_source):
    """Build a bounded alternate series RLC kernel and compare JS waveforms.

    The caller must independently require both ordinary checked export
    comparisons and the native cross-audit before publishing any source.
    """
    from circuit2dsp.second_order import series_rlc_terms
    series_rlc_terms(graph)
    audited_graph, model = checked_rlc_model(data)
    if to_netlist(audited_graph) != to_netlist(graph):
        raise ValueError("Series RLC candidate graph differs from the checked input.")
    balanced,impedance=balance_lc_kernel(model,reduce_independent_storage(model,"out"))
    candidate=balanced.source()
    stimulus=np.zeros(SAMPLES); stimulus[0]=1.
    original_audio,original_digest=render_filter(original_source,stimulus)
    candidate_audio,candidate_digest=render_filter(candidate,stimulus)
    if abs(original_audio[-1])>1e-10 or abs(candidate_audio[-1])>1e-10:
        raise ValueError("Series RLC candidate waveform has an unsettled tail.")
    error=float(np.max(abs(original_audio-candidate_audio)))
    # The extended time-domain gate was frozen before balancing. It
    # rejects step/noise mismatches even if the impulse passes.
    values=series_nonimpulse_stimulus()
    original_step,_=render_filter(original_source,values)
    candidate_step,_=render_filter(candidate,values)
    native_step,identity=render_native(candidate,values)
    js_error=float(np.max(abs(original_step-candidate_step)))
    native_error=float(np.max(abs(native_step-candidate_step)))
    return candidate,{"original_source_sha256":sha256(original_source.encode()).hexdigest(),
                      "candidate_source_sha256":sha256(candidate.encode()).hexdigest(),
                      "original_js_sha256":original_digest,"candidate_js_sha256":candidate_digest,
                      "waveform_peak_v":error,"waveform_limit_v":1e-10,
                      "waveform_witness":peak_witness(candidate_audio,original_audio,unit="V"),
                      "state_balance":{"current_scale_ohms":impedance,"rule":"nearest power of two to sqrt(L/C)"},
                      "nonimpulse":{"stimulus_sha256":sha256(values.astype("<f8").tobytes()).hexdigest(),
                                    "samples":len(values),"js_vs_original_peak_v":js_error,
                                    "native_vs_js_peak_v":native_error,"js_limit_v":1e-10,
                                    "native_limit_v":NATIVE_WAVEFORM_V,
                                    "native_identity":identity,
                                    "js_witness":peak_witness(candidate_step,original_step,unit="V"),
                                    "native_witness":peak_witness(native_step,candidate_step,unit="V"),
                                    "passed":js_error<=1e-10 and native_error<=NATIVE_WAVEFORM_V},
                      "passed":error<=1e-10 and js_error<=1e-10 and native_error<=NATIVE_WAVEFORM_V}


if __name__ == "__main__":
    main()
