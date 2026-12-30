"""Verify a signed Sallen-Key correction bundle's integrity, not authenticity."""
import argparse
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import re
import stat
import subprocess
import sys

import numpy as np

from circuit2dsp.circuit_graph import to_netlist
from circuit2dsp.kicad_spice import read_uploaded_netlist
from circuit2dsp.second_order import experimental_sallen_key_signed_delta_source,second_order_model
from circuit2vult.validate import (AC_IMPULSE_TAIL_LIMIT,AC_IMPULSE_TAIL_WINDOW,
                                  MAX_AC_IMPULSE_SAMPLES,compare_filter,UnverifiedBlock)
from scripts.check_mna_native_render import HARNESS
from scripts.check_mna_reduction import NATIVE_WAVEFORM_V
from scripts.check_sallen_product_migration import NATIVE_WRAPPER,migration_stimulus
from scripts.check_sallen_signed_export import signed_scope,signed_candidate,two_word_scope,two_word_candidate
from circuit2dsp.sallen_precision import experimental_two_word_sallen_source
from scripts.report_rc_fidelity import IMPLEMENTATION_LIMITS,SAMPLES

FILES={"report.json","circuit.cir","Circuit.vult"}
HASH=re.compile(r"[0-9a-f]{64}")
NUM_LIMITS={
    "reference_precision_convergence_v":1e-14,
    "candidate_js_vs_reference_v":1e-10,
    "candidate_native_vs_js_v":NATIVE_WAVEFORM_V,
    "candidate_native_impulse_vs_js_v":NATIVE_WAVEFORM_V,
    "reference_tail_v":1e-10,
    "candidate_js_tail_v":1e-10,
    "candidate_native_tail_v":NATIVE_WAVEFORM_V,
    "candidate_native_impulse_tail_v":1e-8,
}
OTHER_METRICS={"original_js_vs_reference_v","original_native_vs_js_v",
               "candidate_vs_original_js_v","candidate_native_vs_proxy_v_per_v"}


def require(condition,reason):
    if not condition:
        raise ValueError(reason)


def unique_object(pairs):
    result={}
    for key,value in pairs:
        require(key not in result,f"Duplicate JSON key: {key}")
        result[key]=value
    return result


def invalid_constant(value):
    raise ValueError(f"Invalid JSON constant: {value}")


def read_regular(path,limit,*,dir_fd=None):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=dir_fd)
    try:
        require(stat.S_ISREG(os.fstat(fd).st_mode),f"Not a regular file: {path}")
        with os.fdopen(fd,"rb",closefd=False) as stream:
            data=stream.read(limit+1)
        require(len(data)<=limit,f"File exceeds verification size bound: {path}")
        return data
    finally:
        os.close(fd)


def numeric(value):
    try:
        return type(value) in (int,float) and math.isfinite(value) and value>=0
    except OverflowError:
        return False


def check_hash(value):
    return type(value) is str and HASH.fullmatch(value) is not None


def verify_ac_points(points,errors):
    """Reconcile the measured 64-point grid and aggregate AC errors.

    This detects an altered per-frequency receipt with unchanged totals.
    It does not recreate the original complex waveforms or authenticate it.
    """
    require(type(points) is list and len(points)==64 and all(type(x) is dict for x in points),
            "AC point population differs.")
    hz=np.geomspace(20,20000,64)
    analog=48000/np.pi*np.tan(np.pi*hz/48000)
    axes=(("hz",hz),("analog_hz",analog))
    for key,expected in axes:
        actual=[point.get(key) for point in points]
        require(all(numeric(v) and v>0 for v in actual)
                and np.allclose(np.asarray(actual,dtype=float),expected,rtol=1e-12,atol=1e-12),
                "AC measured frequency grid differs.")
    for point_key,max_key,rms_key in (("gain_error_db","max_gain_db","rms_gain_db"),
                                      ("phase_error_deg","max_phase_deg","rms_phase_deg")):
        values=[point.get(point_key) for point in points]
        require(all(type(v) in (int,float) and numeric(abs(v)) for v in values),
                "AC point error is missing or nonfinite.")
        values=np.asarray(values,dtype=float)
        maximum=float(np.max(abs(values)))
        # Check the bound before squaring to avoid overflow on malformed receipts.
        require(maximum<=IMPLEMENTATION_LIMITS[max_key],"AC point error exceeds limit.")
        rms=float(np.sqrt(np.mean(values*values)))
        require(math.isclose(maximum,errors[max_key],rel_tol=1e-9,abs_tol=1e-12)
                and math.isclose(rms,errors[rms_key],rel_tol=1e-9,abs_tol=1e-12),
                "AC aggregate errors disagree with point data.")


def verify_measurement(row,source_hash,netlist_hash,*,expected_model="sallen_key"):
    require(type(row) is dict and row.get("model")==expected_model
            and row.get("sample_rate_hz")==48000
            and row.get("source_sha256")==source_hash
            and row.get("netlist_sha256")==netlist_hash
            and check_hash(row.get("kernel_sha256")),
            "AC measurement source, scope or identity differs.")
    require(row.get("limits")==IMPLEMENTATION_LIMITS,"AC limits differ.")
    errors=row.get("errors")
    require(type(errors) is dict and set(errors)=={"max_gain_db","rms_gain_db","max_phase_deg","rms_phase_deg"}
            and all(numeric(v) for v in errors.values())
            and all(errors[k]<=v for k,v in IMPLEMENTATION_LIMITS.items()),
            "AC errors missing or outside limits.")
    verify_ac_points(row.get("points"),errors)
    frames=row.get("samples")
    require(type(frames) is int and frames in {SAMPLES,2*SAMPLES,4*SAMPLES,8*SAMPLES},
            "Unexpected AC impulse length.")
    tail=row.get("impulse_tail")
    require(type(tail) is dict and tail.get("window_samples")==AC_IMPULSE_TAIL_WINDOW
            and tail.get("limit_abs")==AC_IMPULSE_TAIL_LIMIT
            and tail.get("max_samples")==MAX_AC_IMPULSE_SAMPLES
            and numeric(tail.get("peak_abs")) and tail["peak_abs"]<=AC_IMPULSE_TAIL_LIMIT,
            "AC impulse tail evidence differs.")


def verify_native(identity,wrapper,recorded_size):
    require(type(identity) is dict and identity.get("target")=="native C++17 IEEE binary32, FMA contraction off"
            and type(identity.get("compiler")) is str and bool(identity["compiler"])
            and identity.get("harness_sha256")==sha256(HARNESS.encode()).hexdigest()
            and check_hash(identity.get("generated_cpp_sha256"))
            and check_hash(identity.get("generated_header_sha256")),
            "Native identity missing or unsupported.")
    require(type(wrapper) is dict and wrapper.get("wrapper_passed") is True
            and wrapper.get("harness_sha256")==sha256(NATIVE_WRAPPER.encode()).hexdigest()
            and wrapper.get("generated_cpp_sha256")==identity["generated_cpp_sha256"]
            and wrapper.get("generated_header_sha256")==identity["generated_header_sha256"]
            and type(recorded_size) is int and recorded_size>0
            and type(wrapper.get("filter_context_bytes")) is int
            and wrapper["filter_context_bytes"]==recorded_size
            and type(wrapper.get("process_context_bytes")) is int
            and wrapper["process_context_bytes"]>0,
            "Native wrapper receipt does not match waveform target.")


def verify(directory,input_path,*,remeasure=False,two_word=None):
    require(two_word is None or two_word in ("direct","signed"),"Select a known explicit two-word form.")
    receipt_key="sallen_precision" if two_word is None else "sallen_two_word"
    wrong_receipt="sallen_two_word" if two_word is None else "sallen_precision"
    require(os.name=="posix" and hasattr(os,"O_NOFOLLOW") and hasattr(os,"O_DIRECTORY")
            and hasattr(os,"O_NONBLOCK"),"Receipt verification requires supported POSIX file flags.")
    data=read_regular(input_path,65536)
    # Anchor all reads to one opened directory; never follow bundle members
    # as symlinks or open a device/server-supplied special file.
    fd=os.open(directory,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        require(set(os.listdir(fd))==FILES,"Bundle has missing or extra entries.")
        report=json.loads(read_regular("report.json",16*1024*1024,dir_fd=fd),
                          object_pairs_hook=unique_object,parse_constant=invalid_constant)
        normalized=read_regular("circuit.cir",65536,dir_fd=fd)
        source=read_regular("Circuit.vult",65536,dir_fd=fd)
    finally:
        os.close(fd)
    require(type(report) is dict and report.get("status")=="passed" and report.get("input_kind")=="netlist"
            and report.get("analysis")=="ac" and report.get("hardware")=="not_run"
            and not any(k in report for k in ("mna_kernel","mna_audit","wdf","attenuator_model",wrong_receipt)),
            "Unexpected signed correction bundle scope.")
    input_hash=sha256(data).hexdigest()
    require(report.get("input_sha256")==input_hash,"Original input SHA-256 differs.")
    graph=read_uploaded_netlist(data)
    case=(signed_scope(data,graph) if two_word is None else two_word_scope(data,graph,form=two_word))
    expected_deck=to_netlist(graph).encode()
    require(normalized==expected_deck,"Normalized circuit differs from original input.")
    try:
        report_deck=to_netlist(report["graph"]).encode()
    except (KeyError,TypeError,ValueError,AttributeError) as exc:
        raise ValueError("Malformed report graph.") from exc
    require(report_deck==expected_deck,"Report graph differs from original input.")
    old=second_order_model(graph)[2].encode()
    expected_source=(experimental_sallen_key_signed_delta_source(graph) if two_word is None else
                     experimental_two_word_sallen_source(graph,form=two_word)).encode()
    require(source==expected_source,"Candidate source differs from exact graph-derived realization.")
    net_hash=sha256(normalized).hexdigest()
    source_hash=sha256(source).hexdigest()
    old_hash=sha256(old).hexdigest()

    correction=report.get(receipt_key)
    require(type(correction) is dict and correction.get("status")=="passed"
            and correction.get("original_analysis")=="ac","Signed correction did not pass.")
    evidence=correction.get("comparison")
    require(type(evidence) is dict and evidence.get("status")=="passed"
            and evidence.get("candidate_passed") is True
            and evidence.get("ordinary_candidate_gate") is True
            and evidence.get("baseline")=={"status":"passed"}
            and evidence.get("input_sha256")==input_hash
            and evidence.get("original_source_sha256")==old_hash
            and evidence.get("candidate_source_sha256")==source_hash,
            "Correction receipt identities or status differ.")
    require((two_word is None and "form" not in correction and "form" not in evidence) or
            (two_word is not None and correction.get("form")==evidence.get("form")==two_word),
            "Correction form differs from the requested receipt.")
    require(evidence.get("values")==list(case.literals)
            and evidence.get("stimulus_sha256")==sha256(migration_stimulus().astype("<f8").tobytes()).hexdigest()
            and check_hash(evidence.get("candidate_js_sha256")),
            "Correction reference values or stimulus identity differs.")
    verify_measurement(correction.get("original_measurement"),old_hash,net_hash)
    verify_measurement(report.get("measurement"),source_hash,net_hash)
    require(evidence.get("candidate_measurement")==report["measurement"]
            and evidence.get("impulse_samples")==report["measurement"]["samples"],
            "Top-level and nested AC receipts differ.")
    metrics=evidence.get("metrics")
    require(type(metrics) is dict and set(metrics)==set(NUM_LIMITS)|OTHER_METRICS
            and all(numeric(x) for x in metrics.values())
            and all(metrics[key]<=limit for key,limit in NUM_LIMITS.items()),
            "Correction metrics missing or outside unchanged limits.")
    verify_native(evidence.get("old_native_identity"),evidence.get("original_wrapper"),
                  evidence.get("original_context_bytes"))
    verify_native(evidence.get("candidate_native_identity"),evidence.get("candidate_wrapper"),
                  evidence.get("candidate_context_bytes"))
    # The receipt stores only aggregate native-vs-proxy data and hashes,
    # not the full measured samples. Integrity does not establish that
    # an untrusted author actually ran the measurements.
    result={"integrity":"verified","scope":("signed Sallen-Key numerical correction at 48000 Hz" if two_word is None
                 else f"two-word {two_word} high-Q Sallen-Key numerical correction at 48000 Hz"),
            "input_sha256":input_hash,"candidate_source_sha256":source_hash,
            "authenticity":"not_verified","remeasurement":"not_run","hardware":"not_run"}
    if remeasure:
        # Execute only freshly generated code for the validated input
        # graph. Never compile or run arbitrary bundle-provided code.
        ordinary=compare_filter("signed_sallen_recheck",normalized.decode(),old.decode())
        require(ordinary.passou,"Remeasured original AC comparison failed.")
        generated,proof=(signed_candidate(data,graph,old.decode(),ordinary.detalhes) if two_word is None else
                         two_word_candidate(data,graph,old.decode(),ordinary.detalhes,form=two_word))
        require(generated.encode()==expected_source and proof.get("candidate_passed") is True
                and proof.get("candidate_source_sha256")==source_hash
                and proof.get("input_sha256")==input_hash
                and proof.get("form")==two_word,
                "Remeasured signed correction failed or differs.")
        result["remeasurement"]="passed"
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path)
    parser.add_argument("--input",type=Path,required=True)
    parser.add_argument("--two-word",choices=("direct","signed"),help="Explicitly verify the requested high-Q form")
    parser.add_argument("--remeasure",action="store_true",
                        help="Also rerun the original and independent candidate software gates locally")
    args=parser.parse_args()
    try:
        result=verify(args.directory,args.input,remeasure=args.remeasure,two_word=args.two_word)
    except (OSError,ValueError,TypeError,OverflowError,RuntimeError,UnverifiedBlock,subprocess.SubprocessError) as exc:
        print(f"Signed receipt rejected: {exc}",file=sys.stderr)
        return 1
    print(json.dumps(result,allow_nan=False))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
