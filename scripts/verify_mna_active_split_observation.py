"""Reconcile external split-observation witnesses; optionally replay actual traces."""
import argparse
import json
from pathlib import Path

import numpy as np

from circuit2vult.vultgen.linear_kernel import reduce_independent_storage
from scripts import check_mna_active_conservation as active
from scripts import check_mna_active_nonimpulse as nonimpulse
from scripts import check_mna_active_split_observation as study
from scripts import check_mna_reduction as audit
from scripts.mna_frequency_receipt import require, digest, sha, finite, native_identity
from scripts.mna_waveform_receipt import validate_peak, waveform_sha
from scripts.verify_mna_active_nonimpulse_receipt import verify_ratio
from scripts.verify_mna_active_receipt import is_binary32
from scripts.verify_sallen_signed_receipt import read_regular, unique_object, invalid_constant

SCOPE = "external pair observation diagnostic; unchanged native scalar waveform gate and product"
SCHEMA = "split-observation-v2"
TRACE_BYTES=len(study.TARGETS)*sum(len(u) for u in study.inputs().values())*len(study.TRACE_WORDS)*8
TRACE_KEYS={"trace_format","trace_payload_bytes","trace_payload_sha256"}
PEAKS = {
    "scalar_waveform": ("js", "scalar"),
    "float32_floor": ("js", "nearest"),
    "pair_waveform": ("js", "pair"),
    "pair_reference": ("pair", "reference"),
    "scalar_js_reference": ("js", "reference"),
    "scalar_roundtrip": ("scalar", "rounded"),
    "low_sign_control": ("js", "wrong_low"),
}
RATIOS = {
    "pair_reference_ratio": ("pair_reference", "pair"),
    "scalar_js_reference_ratio": ("scalar_js_reference", "js"),
}


def verify_samples(row, reference, *, unit, limit, atol):
    n = len(reference)
    hashes = row.get("trace_hashes")
    require(type(hashes) is dict and set(hashes) == {"high","low","pair","reference"}
            and all(sha(value) for value in hashes.values())
            and hashes["reference"] == waveform_sha(reference),
            "Split observation trace identity differs.")
    scalar_wave, floor, roundtrip, low_sign = (row[key] for key in (
        "scalar_waveform","float32_floor","scalar_roundtrip","low_sign_control"))
    trace_ids = {**hashes, "js":scalar_wave["left_sha256"], "scalar":scalar_wave["right_sha256"],
                 "nearest":floor["right_sha256"], "rounded":roundtrip["right_sha256"],
                 "wrong_low":low_sign["right_sha256"]}
    witnesses = row.get("sample_witness")
    require(type(witnesses) is list and 1<=len(witnesses)<=len(PEAKS)+len(RATIOS)+1,
            "Missing or excessive split sample witnesses.")
    samples = {}
    for sample in witnesses:
        require(type(sample) is dict and set(sample)=={"index","high","low","scalar","js","reference"}
                and type(sample["index"]) is int and 0<=sample["index"]<n
                and sample["index"] not in samples and finite(sample["js"]) and finite(sample["reference"])
                and all(is_binary32(sample[key]) for key in ("high","low","scalar"))
                and sample["reference"] == reference[sample["index"]],
                "Split sample witness differs from reference or native format.")
        high, low, js = sample["high"], sample["low"], sample["js"]
        pair = high+low
        require(abs(pair)<=np.finfo(np.float32).max and abs(js)<=np.finfo(np.float32).max,
                "Split reconstructed sample exceeds native format.")
        samples[sample["index"]] = {**sample,"pair":pair,"wrong_low":high-low,
                                    "nearest":float(np.float32(js)),"rounded":float(np.float32(pair))}
    expected_indices = {row[key]["index"] for key in (*PEAKS,*RATIOS)} | {n-1}
    require(list(samples)==sorted(expected_indices),"Split sample witness indices differ.")
    peaks={}
    for key,(left,right) in PEAKS.items():
        peak=row[key]
        peaks[key]=validate_peak(peak,peak["peak_abs"],unit=unit,samples=n,limit=float("inf"),
                                 left_sha=trace_ids[left],right_sha=trace_ids[right])
        sample=samples[peak["index"]]
        require(peak["left"]==sample[left] and peak["right"]==sample[right],
                f"Split peak witness arithmetic differs: {key}.")
    ratios={}
    for key,(absolute,actual) in RATIOS.items():
        ratio=row[key]
        ratios[key]=verify_ratio(ratio,peaks[absolute],reference,unit=unit,atol=atol,rtol=audit.RTOL)
        require(ratio["actual"]==samples[ratio["index"]][actual],"Split ratio sample identity differs.")
    end=samples[n-1]
    require(row["scalar_terminal"]==end["scalar"] and row["pair_terminal"]==end["pair"]
            and floor["peak_abs"]<=scalar_wave["peak_abs"],"Split terminal or nearest floor differs.")
    scalar_ok=scalar_wave["peak_abs"]<=limit and abs(end["scalar"])<=1e-8
    pair_ok=peaks["pair_waveform"]["peak_abs"]<=limit and ratios["pair_reference_ratio"] and abs(end["pair"])<=1e-8
    roundtrip_exact=trace_ids["scalar"]==trace_ids["rounded"]
    numeric_equal=roundtrip["peak_abs"]==0.
    require(not roundtrip_exact or numeric_equal,"Split round-trip hash contradicts its peak.")
    expected={"scalar_passed":scalar_ok,"pair_passed":pair_ok,"roundtrip_exact":roundtrip_exact,
              "numeric_roundtrip_equal":numeric_equal,"low_sign_detected":low_sign["peak_abs"]>limit}
    require(all(row.get(key) is value for key,value in expected.items()),"Split diagnostic decision differs.")
    return expected


def verify(report, *, remeasure=False, priors=None, payload=None):
    require(type(report) is dict and report.get("scope")==SCOPE and report.get("witness_schema")==SCHEMA
            and type(report.get("population")) is int and report["population"]==14
            and type(report.get("cases")) is list and len(report["cases"])==14,
            "Split fixed scope, schema or population differs.")
    if payload is None:
        require(not (TRACE_KEYS & set(report)),"A declared split trace artifact requires its complete file.")
        values=None
    else:
        require(TRACE_KEYS <= set(report) and report["trace_format"]==study.TRACE_FORMAT
                and type(report["trace_payload_bytes"]) is int
                and report["trace_payload_bytes"]==len(payload)==TRACE_BYTES
                and report["trace_payload_sha256"]==digest(payload),"Split trace artifact identity or length differs.")
        values=np.frombuffer(payload,dtype="<f8")
        require(np.isfinite(values).all(),"Nonfinite split trace samples.")
    offset=0
    cases={case.name:case for case in active.POPULATION}
    signals=study.inputs()
    flags=[];cache={}
    rows=iter(report["cases"])
    for case_name,name,kind,impulse_ok,nonimpulse_ok in study.TARGETS:
        for signal,expected in (("impulse",impulse_ok),("nonimpulse",nonimpulse_ok)):
            row=next(rows); case=cases[case_name]; u=signals[signal]
            model=active.build(case)
            key=(case_name,signal)
            if key not in cache:
                cache[key]=nonimpulse.full_reference(model,u)
            trace,diagnostics=cache[key]
            reference=(trace[:,model.node_map[name]-1] if kind=="node" else
                       trace[:,next(b.row for b in model.voltage_branches if b.name==name)])
            current=kind=="voltage_branch"
            unit="A/V" if current else "V/V"
            limit=audit.NATIVE_WAVEFORM_A if current else audit.NATIVE_WAVEFORM_V
            atol=audit.CURRENT_ATOL if current else audit.ATOL
            kernel=reduce_independent_storage(model,name,probe=kind,equilibrate=True)
            sources=study.observation_sources(kernel)
            require(type(row) is dict and row.get("case")==case_name and row.get("probe")==kind+":"+name
                    and row.get("signal")==signal and type(row.get("samples")) is int and row["samples"]==len(u)
                    and row.get("input_sha256")==waveform_sha(u)
                    and row.get("netlist_sha256")==digest(active.reference_deck(case).encode())
                    and row.get("reference_diagnostics")==diagnostics
                    and row.get("source_sha256")=={word:digest(source.encode()) for word,source in sources.items()}
                    and sha(row.get("scalar_js_sha256")) and row.get("unit")==unit
                    and row.get("native_limit")==limit and row.get("expected_scalar_pass") is expected,
                    "Split fixture, source, input or native limits differ.")
            identities=row.get("native_identity")
            require(type(identities) is dict and set(identities)==set(sources),"Split native targets differ.")
            for identity in identities.values():
                native_identity(identity)
            decision=verify_samples(row,reference,unit=unit,limit=limit,atol=atol)
            if values is not None:
                size=len(u)*len(study.TRACE_WORDS)
                js,scalar,high,low,recorded=values[offset:offset+size].reshape(len(study.TRACE_WORDS),len(u))
                offset+=size
                require(waveform_sha(reference)==waveform_sha(recorded),"Split complete reference trace differs.")
                for trace in (scalar,high,low):
                    require(abs(trace).max()<=np.finfo(np.float32).max
                            and waveform_sha(trace)==waveform_sha(trace.astype(np.float32).astype(float)),
                            "Split complete native trace contains non-binary32 values.")
                measured=study.metrics(js,scalar,high,low,reference,current=current)
                require(all(row.get(key)==value for key,value in measured.items()),
                        "Split complete trace witness or decision differs.")
            matched=decision["scalar_passed"] is expected
            status="measured" if matched and decision["roundtrip_exact"] else "failed"
            require(row.get("scalar_classification_matched") is matched and row.get("status")==status,
                    "Split scalar expectation or row status differs.")
            flags.append(decision)
    require(values is None or offset==len(values),"Split trace artifact denominator differs.")
    status="measured" if all(row["status"]=="measured" for row in report["cases"]) else "incomplete"
    require(report.get("status")==status,"Split diagnostic summary differs.")
    prior_matches=compare_priors(report,*priors) if priors is not None else 0
    if remeasure:
        retained=[] if payload is not None else None
        fresh=study.run(retain=retained)
        if retained is not None:
            generated=study.trace_payload(retained)
            fresh.update(trace_format=study.TRACE_FORMAT,trace_payload_bytes=len(generated),
                         trace_payload_sha256=digest(generated))
            require(generated==payload,"Remeasured split trace bytes differ.")
        require(fresh==report,"Remeasured split observation differs.")
    return {"verified":True,"status":status,"population":14,
            "scalar_qualified":sum(x["scalar_passed"] for x in flags),
            "external_pair_qualified":sum(x["pair_passed"] for x in flags),
            "roundtrip_exact":sum(x["roundtrip_exact"] for x in flags),
            "low_sign_detected":sum(x["low_sign_detected"] for x in flags),
            "prior_scalar_matches":prior_matches,"remeasured":remeasure,
            "traces_verified":len(study.TARGETS)*2*len(study.TRACE_WORDS) if values is not None else 0,
            "trace_bytes":TRACE_BYTES if values is not None else 0,
            "scope":("complete recorded split traces and source reconciliation, not external authenticity"
                     if values is not None else "compact witness/source reconciliation, not authentication or full trace proof")}


def compare_priors(report, impulse, nonimpulse_report):
    prior={}
    for name,source in (("impulse",impulse),("nonimpulse",nonimpulse_report)):
        require(type(source) is dict,"Invalid prior active scalar report.")
        rows=source.get("cases")
        require(type(rows) is list and len(rows)==len(active.POPULATION) and source.get("status")=="incomplete"
                and all(type(row) is dict and type(row.get("name")) is str for row in rows),
                "Prior active scalar population differs.")
        indexed={row["name"]:row for row in rows}
        require(set(indexed)=={case.name for case in active.POPULATION},"Prior scalar cases differ.")
        prior[name]=indexed
    for row in report["cases"]:
        signal=row["signal"]
        prev=prior[signal][row["case"]]
        probe=prev["probes"][row["probe"]]
        require(row["input_sha256"]==prev["input_sha256"] and row["netlist_sha256"]==prev["netlist_sha256"]
                and row["source_sha256"]["scalar"]==probe["source_sha256"]
                and row["scalar_js_sha256"]==probe["js_sha256" if signal=="impulse" else "ordered_js_sha256"]
                and row["native_identity"]["scalar"]==probe["native_identity"]
                and row["scalar_waveform"]==probe["native_waveform_witness" if signal=="impulse" else "native_waveform"]
                and row["float32_floor"]==probe["float32_floor_witness" if signal=="impulse" else "float32_floor"]
                and row["scalar_passed"] is probe["native_passed"],
                "Prior scalar source, trace witness or decision differs.")
    return len(report["cases"])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report",type=Path)
    parser.add_argument("--trace-file",type=Path)
    parser.add_argument("--prior-impulse",type=Path)
    parser.add_argument("--prior-nonimpulse",type=Path)
    parser.add_argument("--remeasure",action="store_true")
    args=parser.parse_args()
    try:
        require((args.prior_impulse is None)==(args.prior_nonimpulse is None),"Supply both prior reports or neither.")
        def read(path):
            return json.loads(read_regular(path,1024*1024),object_pairs_hook=unique_object,parse_constant=invalid_constant)
        priors=(read(args.prior_impulse),read(args.prior_nonimpulse)) if args.prior_impulse is not None else None
        payload=read_regular(args.trace_file,TRACE_BYTES) if args.trace_file is not None else None
        print(json.dumps(verify(read(args.report),remeasure=args.remeasure,priors=priors,payload=payload),allow_nan=False))
    except (ValueError,TypeError,KeyError,OSError,OverflowError,np.linalg.LinAlgError) as exc:
        parser.exit(1,f"Invalid split observation receipt: {exc}\n")


if __name__=="__main__":
    main()
