"""Verify an explicit RC/RLC MNA bundle, optionally rerun software gates.

A receipt's complex-frequency witnesses can be reconciled directly.
Neither receipt consistency nor remeasurement authenticates its author.
"""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

from circuit2dsp.circuit_graph import to_netlist
from circuit2dsp.converter import analyze_graph
from circuit2dsp.second_order import series_rlc_terms
from circuit2vult.validate import compare_filter,UnverifiedBlock
from scripts import check_mna_reduction as audit
from scripts.check_mna_native_render import series_nonimpulse_stimulus
from scripts.mna_waveform_receipt import validate_peak
from scripts.mna_conservation import conservation,validate_conservation
from scripts.mna_frequency_receipt import validate_frequency_receipt,native_identity,bounded,sha
from scripts.verify_sallen_signed_receipt import (FILES,read_regular,unique_object,invalid_constant,
                                                  require,verify_measurement)

PROFILES=("rc","rlc","rlc-kernel")


def digest(data):
    return sha256(data).hexdigest()


def expected_sources(data,graph,profile):
    """Rebuild original and candidate from the independently checked graph."""
    original_model=analyze_graph(graph,digest(data))
    old=original_model["source"]
    if profile!="rlc-kernel":
        return old,old,original_model["kind"],None
    series_rlc_terms(graph)
    independently_read,model=audit.checked_rlc_model(data)
    require(to_netlist(independently_read)==to_netlist(graph),"RLC candidate graph differs.")
    balanced,impedance=audit.balance_lc_kernel(model,audit.reduce_independent_storage(model,"out"))
    return old,balanced.source(),original_model["kind"],impedance


def verify_kernel_evidence(report,old,source,net_hash,model_kind,impedance):
    row=report.get("mna_kernel")
    require(type(row) is dict and row.get("status")=="passed" and row.get("original_analysis")=="ac",
            "Series RLC candidate status differs.")
    original=row.get("original_measurement")
    verify_measurement(original,digest(old.encode()),net_hash,expected_model=model_kind)
    comp=row.get("comparison")
    require(type(comp) is dict and comp.get("passed") is True
            and comp.get("original_source_sha256")==digest(old.encode())
            and comp.get("candidate_source_sha256")==digest(source.encode())
            and comp.get("original_js_sha256")==original["kernel_sha256"]
            and comp.get("candidate_js_sha256")==report["measurement"]["kernel_sha256"]
            and comp.get("waveform_limit_v")==1e-10 and bounded(comp.get("waveform_peak_v"),1e-10)
            and comp.get("state_balance")=={"current_scale_ohms":impedance,"rule":"nearest power of two to sqrt(L/C)"},
            "Series RLC candidate identity, balance or waveform differs.")
    validate_peak(comp.get("waveform_witness"),comp.get("waveform_peak_v"),unit="V",
                  samples=audit.SAMPLES,limit=1e-10,
                  left_sha=report["mna_audit"]["product"]["impulse_js_sha256"])
    non=comp.get("nonimpulse")
    values=series_nonimpulse_stimulus()
    require(type(non) is dict and non.get("passed") is True
            and non.get("stimulus_sha256")==digest(values.astype("<f8").tobytes())
            and non.get("samples")==len(values)
            and non.get("js_limit_v")==1e-10 and non.get("native_limit_v")==audit.NATIVE_WAVEFORM_V
            and bounded(non.get("js_vs_original_peak_v"),1e-10)
            and bounded(non.get("native_vs_js_peak_v"),audit.NATIVE_WAVEFORM_V),
            "Series RLC nonimpulse witness or limits differ.")
    js=validate_peak(non.get("js_witness"),non.get("js_vs_original_peak_v"),
                     unit="V",samples=len(values),limit=1e-10)
    validate_peak(non.get("native_witness"),non.get("native_vs_js_peak_v"),unit="V",
                  samples=len(values),limit=audit.NATIVE_WAVEFORM_V,right_sha=js["left_sha256"])
    identity=non.get("native_identity")
    native_identity(identity)
    product_native=report["mna_audit"]["product"]["native_float32"]
    require(all(identity.get(k)==product_native.get(k) for k in
                ("target","compiler","harness_sha256","generated_cpp_sha256","generated_header_sha256")),
            "Series RLC impulse and nonimpulse native identities differ.")


def validate_report(data,normalized,source,report,*,profile):
    """Reconcile a complete in-memory report against exact artifacts."""
    require(profile in PROFILES,"Choose the exact MNA receipt profile.")
    rlc=profile!="rc";kernel=profile=="rlc-kernel"
    require(type(report) is dict and report.get("status")=="passed" and report.get("hardware")=="not_run"
            and report.get("analysis")=="ac" and report.get("input_kind")=="netlist"
            and report.get("input_sha256")==digest(data)
            and not any(k in report for k in ("sallen_precision","sallen_two_word","wdf","attenuator_model"))
            and ("mna_kernel" in report)==kernel,
            "MNA bundle input, status or requested profile differs.")
    graph,_=(audit.checked_rlc_model(data) if rlc else audit.checked_model(data))
    require(normalized==to_netlist(graph).encode(),"MNA normalized circuit differs.")
    require(isinstance(report.get("graph"),dict) and to_netlist(report["graph"]).encode()==normalized,
            "MNA report graph differs.")
    old,candidate,kind,impedance=expected_sources(data,graph,profile)
    require(source==candidate.encode(),"MNA source differs from graph-derived requested profile.")
    net_hash=digest(normalized)
    verify_measurement(report.get("measurement"),digest(source),net_hash,expected_model=kind)
    receipt=report.get("mna_audit")
    probes=validate_frequency_receipt(receipt,data,graph,candidate,rlc=rlc,native_float=kernel)
    validate_conservation(graph,receipt)
    require(receipt["product"]["compiled_js_sha256"]==report["measurement"]["kernel_sha256"],
            "MNA product JS and ordinary AC kernel identities differ.")
    if kernel:
        verify_kernel_evidence(report,old,candidate,net_hash,kind,impedance)
    result={"integrity":"verified","profile":profile,"probes":probes,"input_sha256":digest(data),
            "source_sha256":digest(source),"authenticity":"not_verified","remeasurement":"not_run","hardware":"not_run"}
    return result,graph,old,candidate


def verify(directory,input_path,*,profile,remeasure=False):
    require(profile in PROFILES,"Choose the exact MNA receipt profile.")
    rlc=profile!="rc";kernel=profile=="rlc-kernel"
    require(os.name=="posix" and all(hasattr(os,k) for k in ("O_NOFOLLOW","O_DIRECTORY","O_NONBLOCK")),
            "Receipt verification needs supported POSIX file flags.")
    data=read_regular(input_path,65536)
    fd=os.open(directory,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        require(set(os.listdir(fd))==FILES,"MNA bundle has missing or extra entries.")
        report=json.loads(read_regular("report.json",16*1024*1024,dir_fd=fd),
                          object_pairs_hook=unique_object,parse_constant=invalid_constant)
        normalized=read_regular("circuit.cir",65536,dir_fd=fd)
        source=read_regular("Circuit.vult",65536,dir_fd=fd)
    finally:
        os.close(fd)
    result,graph,old,candidate=validate_report(data,normalized,source,report,profile=profile)
    if remeasure:
        # Only the locally regenerated source may run, never bundle code.
        ordinary=compare_filter("mna_receipt_original",normalized.decode(),old)
        require(ordinary.passou,"Remeasured original comparison failed.")
        if kernel:
            regenerated,proof=audit.series_rlc_candidate(data,graph,old)
            require(regenerated==candidate and proof.get("passed") is True,"Remeasured candidate waveform failed.")
            candidate_ac=compare_filter("mna_receipt_candidate",normalized.decode(),candidate)
            require(candidate_ac.passou,"Remeasured candidate AC comparison failed.")
        fresh=audit.compare_checked_product(data,graph,candidate,rlc=rlc,native_float=kernel)
        fresh["profile"]="rlc" if rlc else "rc"
        validate_frequency_receipt(fresh,data,graph,candidate,rlc=rlc,native_float=kernel)
        require(conservation(graph,fresh)["status"]=="passed","Remeasured MNA conservation failed.")
        result["remeasurement"]="passed"
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path)
    parser.add_argument("--input",required=True,type=Path)
    parser.add_argument("--profile",required=True,choices=PROFILES)
    parser.add_argument("--remeasure",action="store_true")
    args=parser.parse_args()
    try:
        result=verify(args.directory,args.input,profile=args.profile,remeasure=args.remeasure)
    except (ValueError,OSError,TypeError,KeyError,OverflowError,RuntimeError,UnverifiedBlock,subprocess.SubprocessError) as exc:
        print(f"MNA receipt rejected: {exc}",file=sys.stderr)
        return 1
    print(json.dumps(result,allow_nan=False))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
