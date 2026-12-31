"""Verify complete original and extended RC traces without promoting tail refusals."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from circuit2vult.vultgen.linear_kernel import reduce_independent_storage
from circuit2vult.vultgen.linear_two_word import two_word_source
from scripts import check_mna_active_conservation as active
from scripts import check_mna_active_nonimpulse as nonimpulse
from scripts import check_mna_ordered_rc_tail as study
from scripts import check_mna_reduction as audit
from scripts.check_mna_native_render import series_nonimpulse_stimulus
from scripts.mna_frequency_receipt import require,sha,native_identity
from scripts.mna_waveform_receipt import peak_witness,waveform_sha
from scripts.verify_sallen_signed_receipt import read_regular,unique_object,invalid_constant

SCOPE="extended passive RC nonimpulse diagnostic only; original gate unchanged"
BYTES=len(study.POPULATION)*5*len(study.TRACE_WORDS)*(study.ORIGINAL_SAMPLES+study.DIAGNOSTIC_SAMPLES)*8


def verify_capture(case,row,model,raw,u,*,extended=False):
    full,diagnostics=nonimpulse.full_reference(model,u)
    prefix=study.ORIGINAL_SAMPLES if extended else None
    require(type(row) is dict and row.get("name")==case.name and type(row.get("samples")) is int and row["samples"]==len(u)
            and type(row.get("rate")) is int and row["rate"]==audit.FS and row.get("input_sha256")==waveform_sha(u)
            and row.get("netlist_sha256")==sha256(active.reference_deck(case).encode()).hexdigest()
            and row.get("reference_diagnostics")==diagnostics,"RC tail capture fixture or input differs.")
    if extended:
        require(row.get("diagnostic_input_prefix_sha256")==waveform_sha(u[:prefix]),"RC tail input prefix differs.")
    else:
        require("diagnostic_input_prefix_sha256" not in row,"Original RC capture cannot claim diagnostic extension.")
    def node(index):return full[:,index-1] if index else np.zeros(len(u))
    targets={"node:"+name:(name,"node",node(index)) for name,index in model.node_map.items() if name not in ("0","GND","in")}
    targets.update({"capacitor:"+b.name:(b.name,"capacitor",node(b.positive)-node(b.negative)) for b in model.capacitor_branches})
    targets.update({"voltage_branch:"+b.name:(b.name,"voltage_branch",full[:,b.row]) for b in model.voltage_branches})
    probes=row.get("probes")
    require(type(probes) is dict and probes.keys()==targets.keys()==raw.keys() and len(probes)==5,
            "RC tail probe labels differ.")
    flags=[]
    for label,(name,kind,ref) in targets.items():
        traces=raw[label];p=probes[label]
        r,old,js,native=(traces[word] for word in study.TRACE_WORDS)
        require(waveform_sha(r)==waveform_sha(ref),"RC tail independent reference trace differs.")
        require(abs(native).max()<=np.finfo(np.float32).max
                and waveform_sha(native)==waveform_sha(native.astype(np.float32).astype(float)),
                "RC tail native trace contains non-binary32 values.")
        current=kind=="voltage_branch"
        unit="A/V" if current else "V/V"
        limit=audit.NATIVE_WAVEFORM_A if current else audit.NATIVE_WAVEFORM_V
        atol=audit.CURRENT_ATOL if current else audit.ATOL
        kernel=reduce_independent_storage(model,name,probe=kind,equilibrate=True)
        require(type(p) is dict and p.get("unit")==unit and p.get("native_limit")==limit
                and p.get("source_sha256")==sha256(two_word_source(kernel,ordered=True).encode()).hexdigest()
                and p.get("ordinary_source_sha256")==sha256(kernel.source().encode()).hexdigest()
                and sha(p.get("ordinary_js_sha256")) and sha(p.get("ordered_js_sha256")),
                "RC tail source, unit or limit differs.")
        native_identity(p.get("native_identity"))
        ordinary=peak_witness(old,ref,unit=unit)
        ordered=peak_witness(js,ref,unit=unit)
        native_w=peak_witness(js,native,unit=unit)
        floor=peak_witness(js,js.astype(np.float32).astype(float),unit=unit)
        witnesses={"ordinary_reference":ordinary,"ordered_reference":ordered,"native_waveform":native_w,
                   "float32_floor":floor,
                   "ordinary_reference_ratio":nonimpulse.ratio_witness(old,ref,unit=unit,atol=atol,rtol=audit.RTOL),
                   "ordered_reference_ratio":nonimpulse.ratio_witness(js,ref,unit=unit,atol=atol,rtol=audit.RTOL),
                   "ordinary_terminal":float(old[-1]),"ordered_terminal":float(js[-1]),"native_terminal":float(native[-1])}
        require(all(p.get(k)==v for k,v in witnesses.items()),"RC tail complete waveform or terminal witness differs.")
        decisions={"ordinary_passed":bool(np.allclose(old,ref,atol=atol,rtol=audit.RTOL) and abs(old[-1])<=1e-10),
                   "js_passed":bool(np.allclose(js,ref,atol=atol,rtol=audit.RTOL) and abs(js[-1])<=1e-10),
                   "native_passed":bool(native_w["peak_abs"]<=limit and abs(native[-1])<=1e-8)}
        require(all(p.get(k) is v for k,v in decisions.items()),"RC tail qualification flag differs.")
        if extended:
            identity={"samples":prefix,"reference_sha256":waveform_sha(ref[:prefix]),
                      "ordinary_js_sha256":waveform_sha(old[:prefix]),"ordered_js_sha256":waveform_sha(js[:prefix]),
                      "native_sha256":waveform_sha(native[:prefix]),"reference_terminal":float(ref[prefix-1])}
            require(p.get("diagnostic_prefix")==identity and p.get("diagnostic_reference_terminal")==float(ref[-1]),
                    "RC tail diagnostic prefix or reference terminal differs.")
        else:
            require("diagnostic_prefix" not in p and "diagnostic_reference_terminal" not in p,
                    "Original RC probe cannot claim extended evidence.")
        flags.append(tuple(decisions.values()))
    require(row.get("status")==("passed" if all(all(flag) for flag in flags) else "incomplete"),
            "RC tail capture qualification differs.")
    return flags


def verify(report,payload,*,prior=None,remeasure=False):
    require(type(report) is dict and report.get("scope")==SCOPE and type(report.get("population")) is int
            and report["population"]==len(study.POPULATION)
            and type(report.get("original_samples")) is int and report["original_samples"]==study.ORIGINAL_SAMPLES
            and type(report.get("diagnostic_samples")) is int and report["diagnostic_samples"]==study.DIAGNOSTIC_SAMPLES
            and type(report.get("cases")) is list and len(report["cases"])==len(study.POPULATION)
            and report.get("trace_format")==study.TRACE_FORMAT and type(report.get("trace_payload_bytes")) is int
            and report["trace_payload_bytes"]==len(payload)==BYTES
            and report.get("trace_payload_sha256")==sha256(payload).hexdigest(),"RC tail artifact identity or population differs.")
    values=np.frombuffer(payload,dtype="<f8")
    require(np.isfinite(values).all(),"Nonfinite RC tail trace samples.")
    offset=0;original_flags=[];extended_flags=[];prefixes=0;prior_matches=0
    if prior is not None:
        require(type(prior) is dict and prior.get("status")=="incomplete" and type(prior.get("cases")) is list
                and len(prior["cases"])==6,"Prior RC population differs.")
        old={row["name"]:row for row in prior["cases"]}
        require(set(old)=={case.name for case in study.rc.POPULATION},"Prior RC names differ.")
    for case,row in zip(study.POPULATION,report["cases"],strict=True):
        require(type(row) is dict and row.get("name")==case.name and row.get("status")=="measured",
                "RC tail case identity or measurement status differs.")
        model=active.build(case)
        reduce_independent_storage(model,"out")
        original=row["original"];extended=row["extended_diagnostic"]
        short={};long={}
        require(type(original.get("probes")) is dict and len(original["probes"])==5,"RC tail probe population differs.")
        for label in sorted(original["probes"]):
            for traces,length in ((short,study.ORIGINAL_SAMPLES),(long,study.DIAGNOSTIC_SAMPLES)):
                size=len(study.TRACE_WORDS)*length
                traces[label]=dict(zip(study.TRACE_WORDS,values[offset:offset+size].reshape(len(study.TRACE_WORDS),length),strict=True))
                offset+=size
        original_flags.extend(verify_capture(case,original,model,short,series_nonimpulse_stimulus()))
        extended_flags.extend(verify_capture(case,extended,model,long,study.stimulus(),extended=True))
        require(type(row.get("prefixes_verified")) is int and row["prefixes_verified"]==study.verify_prefix(original,extended),"RC tail prefix denominator differs.")
        for label in short:
            for word in study.TRACE_WORDS:
                require(short[label][word].tobytes()==long[label][word][:study.ORIGINAL_SAMPLES].tobytes(),
                        "RC tail actual original prefix bytes differ.")
                prefixes+=1
        if prior is not None:
            require(original==old[case.name]["nonimpulse"],"Previous RC case report differs.")
            prior_matches+=1
    require(offset==len(values) and report.get("status")=="measured","RC tail artifact denominator or summary differs.")
    if remeasure:
        retained=[]
        fresh=study.run(retain=retained)
        generated=study.trace_payload(retained)
        fresh.update(trace_format=study.TRACE_FORMAT,trace_payload_bytes=len(generated),trace_payload_sha256=sha256(generated).hexdigest())
        require(generated==payload and fresh==report,"Remeasured RC tail report or traces differ.")
    return {"verified":True,"status":"measured","population":len(study.POPULATION),
            "original_js_qualified":sum(f[1] for f in original_flags),"original_native_qualified":sum(f[2] for f in original_flags),
            "extended_js_qualified":sum(f[1] for f in extended_flags),"extended_native_qualified":sum(f[2] for f in extended_flags),
            "prefix_traces_verified":prefixes,"trace_bytes":BYTES,"prior_case_matches":prior_matches,
            "remeasured":remeasure,"authenticity":"not_verified"}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report",type=Path)
    parser.add_argument("--trace-file",type=Path,required=True)
    parser.add_argument("--prior-rc",type=Path)
    parser.add_argument("--remeasure",action="store_true")
    args=parser.parse_args()
    try:
        def read(path):
            return json.loads(read_regular(path,1024*1024),object_pairs_hook=unique_object,parse_constant=invalid_constant)
        prior=read(args.prior_rc) if args.prior_rc is not None else None
        print(json.dumps(verify(read(args.report),read_regular(args.trace_file,BYTES),prior=prior,remeasure=args.remeasure),allow_nan=False))
    except (ValueError,TypeError,KeyError,OSError,OverflowError,np.linalg.LinAlgError) as exc:
        parser.exit(1,f"Invalid RC tail receipt: {exc}\n")


if __name__=="__main__":
    main()
