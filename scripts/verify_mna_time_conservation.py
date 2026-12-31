"""Reconcile a fixed passive temporal-conservation report from complete sample traces."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from circuit2vult.vultgen.linear_kernel import reduce_independent_storage,balance_lc_kernel
from circuit2vult.vultgen.linear_two_word import two_word_source
from scripts import check_mna_active_conservation as active
from scripts import check_mna_active_nonimpulse as nonimpulse
from scripts import check_mna_reduction as audit
from scripts import check_mna_series_variants as rlc
from scripts import check_mna_time_conservation as study
from scripts.check_mna_native_render import series_nonimpulse_stimulus
from scripts.mna_frequency_receipt import require,sha,native_identity
from scripts.mna_waveform_receipt import peak_witness,waveform_sha
from scripts.verify_sallen_signed_receipt import read_regular,unique_object,invalid_constant

SAMPLES=4096
PROBES=5
CASES=6
BYTES=CASES*PROBES*3*SAMPLES*8


def expected_models():
    for case in study.RC:
        yield case,active.build(case)
    for stratum,order in study.RLC:
        case=study.series_case(stratum,order)
        _,model=audit.checked_rlc_model(rlc.deck(stratum,order))
        case=active.Case(case.name,tuple(active.Part(p.name if p.kind=="V" else p.name.lower(),p.kind,p.nodes,p.value) for p in case.parts))
        yield case,model


def verify(report,payload,*,remeasure=False):
    require(type(report) is dict and report.get("scope")=="passive discrete graph conservation; no product change"
            and report.get("population")==CASES and type(report.get("cases")) is list and len(report["cases"])==CASES
            and report.get("trace_format")==study.TRACE_FORMAT and report.get("trace_payload_bytes")==len(payload)==BYTES
            and report.get("trace_payload_sha256")==sha256(payload).hexdigest(),"Temporal bundle identity or population differs.")
    values=np.frombuffer(payload,dtype="<f8").reshape(CASES,PROBES,3,SAMPLES)
    require(np.isfinite(values).all(),"Nonfinite temporal trace bytes.")
    u=series_nonimpulse_stimulus()
    complete=[]
    for ix,((case,model),row) in enumerate(zip(expected_models(),report["cases"])):
        full,diagnostics=nonimpulse.full_reference(model,u)
        require(type(row) is dict and row.get("name")==case.name and row.get("input_sha256")==waveform_sha(u)
                and row.get("reference_diagnostics")==diagnostics,"Temporal fixture or reference differs.")
        def node(index):return full[:,index-1] if index else np.zeros(len(u))
        target={"node:"+name:(name,"node",node(index)) for name,index in model.node_map.items() if name not in ("0","GND","in")}
        target.update({"capacitor:"+b.name:(b.name,"capacitor",node(b.positive)-node(b.negative)) for b in model.capacitor_branches})
        target.update({"inductor:"+b.name:(b.name,"inductor",full[:,b.row]) for b in model.inductor_branches})
        target.update({"voltage_branch:"+b.name:(b.name,"voltage_branch",full[:,b.row]) for b in model.voltage_branches})
        probes=row.get("probes")
        require(type(probes) is dict and probes.keys()==target.keys() and len(probes)==PROBES,
                "Temporal probe labels differ.")
        raw={}
        qualifications=[]
        for j,label in enumerate(sorted(target)):
            name,kind,ref=target[label]
            current=kind in ("inductor","voltage_branch")
            unit="A/V" if current else "V/V"
            r,js,native=values[ix,j]
            require(waveform_sha(ref)==waveform_sha(r),"Temporal unreduced reference trace differs.")
            require(abs(native).max()<=np.finfo(np.float32).max and np.array_equal(native,native.astype(np.float32).astype(float)),
                    "Temporal native trace contains non-binary32 values.")
            kernel=reduce_independent_storage(model,name,probe=kind)
            if model.inductor_branches:kernel,_=balance_lc_kernel(model,kernel)
            source=two_word_source(kernel,ordered=True)
            p=probes[label]
            require(type(p) is dict and p.get("unit")==unit and p.get("source_sha256")==sha256(source.encode()).hexdigest()
                    and sha(p.get("js_identity")),"Temporal source or unit identity differs.")
            native_identity(p.get("native_identity"))
            ref_w=peak_witness(js,ref,unit=unit)
            wave=peak_witness(js,native,unit=unit)
            require(p.get("js_reference")==ref_w and p.get("native_waveform")==wave
                    and p.get("reference_terminal")==float(ref[-1]) and p.get("js_terminal")==float(js[-1])
                    and p.get("native_terminal")==float(native[-1]),"Temporal peak or terminal witness differs.")
            js_ok=bool(np.allclose(js,ref,atol=audit.CURRENT_ATOL if current else audit.ATOL,rtol=audit.RTOL) and abs(js[-1])<=1e-10)
            cpp_ok=bool(wave["peak_abs"]<=(audit.NATIVE_WAVEFORM_A if current else audit.NATIVE_WAVEFORM_V) and abs(native[-1])<=1e-8)
            require(p.get("js_passed") is js_ok and p.get("native_passed") is cpp_ok,"Temporal individual flag differs.")
            qualifications.append(js_ok and cpp_ok)
            raw[label]={"reference":r,"js":js,"native":native,"unit":unit}
        relations=study.check_relations(case,u,raw)
        require(row.get("relations")==relations,"Temporal graph conservation differs.")
        controls={}
        # Match the original capacitor orientation control by model order.
        for label in ("voltage_branch:VIN","capacitor:"+model.capacitor_branches[0].name):
            changed={k:dict(p) for k,p in raw.items()}
            changed[label]["js"]=-changed[label]["js"]
            controls[label]=not study.check_relations(case,u,changed)["js"]["passed"]
        require(row.get("controls")==controls,"Temporal negative controls differ.")
        ok=all(qualifications) and all(p["passed"] for p in relations.values()) and all(controls.values())
        require(row.get("status")==("passed" if ok else "incomplete"),"Temporal case status differs.")
        complete.append(ok)
    status="passed" if all(complete) else "incomplete"
    require(report.get("status")==status,"Temporal population status differs.")
    if remeasure:
        retained=[]
        replay=study.run(retain=retained)
        generated=study.trace_payload(retained)
        replay.update(trace_format=study.TRACE_FORMAT,trace_payload_bytes=len(generated),trace_payload_sha256=sha256(generated).hexdigest())
        require(generated==payload and replay==report,"Remeasured temporal report or traces differ.")
    return {"verified":True,"status":status,"population":len(complete),"fully_qualified":sum(complete),
            "traces":CASES*PROBES*3,"trace_bytes":BYTES,"remeasured":remeasure,"authenticity":"not_verified"}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report",type=Path)
    parser.add_argument("--trace-file",type=Path,required=True)
    parser.add_argument("--remeasure",action="store_true")
    args=parser.parse_args()
    try:
        report=json.loads(read_regular(args.report,1024*1024),object_pairs_hook=unique_object,parse_constant=invalid_constant)
        payload=read_regular(args.trace_file,BYTES)
        print(json.dumps(verify(report,payload,remeasure=args.remeasure),allow_nan=False))
    except (ValueError,TypeError,KeyError,OSError,OverflowError) as exc:
        parser.exit(1,f"Invalid temporal conservation receipt: {exc}\n")


if __name__=="__main__":
    main()
