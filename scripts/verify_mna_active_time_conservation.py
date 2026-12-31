"""Verify complete active temporal graph traces; preserve scalar refusals."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from circuit2vult.vultgen.linear_kernel import reduce_independent_storage
from circuit2vult.vultgen.linear_two_word import two_word_source
from scripts import check_mna_active_conservation as active
from scripts import check_mna_active_nonimpulse as nonimpulse
from scripts import check_mna_active_time_conservation as study
from scripts import check_mna_time_conservation as time_study
from scripts import check_mna_reduction as audit
from scripts.check_mna_native_render import series_nonimpulse_stimulus
from scripts.mna_frequency_receipt import require,sha,native_identity
from scripts.mna_waveform_receipt import peak_witness,waveform_sha
from scripts.verify_sallen_signed_receipt import read_regular,unique_object,invalid_constant

SAMPLES=4096
PROBES=sum(study.COUNTS)
BYTES=PROBES*3*SAMPLES*8


def compare_prior(report,prior):
    require(type(prior) is dict and prior.get("status")=="incomplete"
            and type(prior.get("cases")) is list and len(prior["cases"])==len(active.POPULATION),
            "Prior nonimpulse population differs.")
    previous={row["name"]:row for row in prior["cases"]}
    require(set(previous)=={case.name for case in active.POPULATION},"Prior nonimpulse members differ.")
    count=0
    for case,row in zip(active.POPULATION,report["cases"],strict=True):
        old=previous[case.name]
        require(old["input_sha256"]==row["input_sha256"]
                and old["netlist_sha256"]==sha256(active.reference_deck(case).encode()).hexdigest()
                and old["reference_diagnostics"]==row["reference_diagnostics"]
                and old["probes"].keys()==row["probes"].keys(),"Prior active time fixture differs.")
        for label,p in row["probes"].items():
            q=old["probes"][label]
            require(p["source_sha256"]==q["source_sha256"] and p["js_identity"]==q["ordered_js_sha256"]
                    and p["native_identity"]==q["native_identity"]
                    and p["js_reference"]==q["ordered_reference"] and p["native_waveform"]==q["native_waveform"]
                    and p["js_terminal"]==q["ordered_terminal"] and p["native_terminal"]==q["native_terminal"]
                    and p["js_passed"] is q["js_passed"] and p["native_passed"] is q["native_passed"],
                    "Prior active scalar trace witness or decision differs.")
            count+=1
    return count


def verify(report,payload,*,remeasure=False,prior=None):
    require(type(report) is dict and report.get("scope")==study.SCOPE
            and type(report.get("population")) is int and report["population"]==len(active.POPULATION)
            and type(report.get("cases")) is list and len(report["cases"])==len(active.POPULATION)
            and report.get("trace_format")==study.TRACE_FORMAT
            and report.get("trace_payload_bytes")==len(payload)==BYTES
            and report.get("trace_payload_sha256")==sha256(payload).hexdigest(),
            "Active temporal bundle identity or population differs.")
    values=np.frombuffer(payload,dtype="<f8").reshape(PROBES,3,SAMPLES)
    require(np.isfinite(values).all(),"Nonfinite active temporal trace bytes.")
    u=series_nonimpulse_stimulus()
    offset=0; complete=[]; flags=[]; coherence=[]; control_counts=[]
    for case,count,row in zip(active.POPULATION,study.COUNTS,report["cases"],strict=True):
        model=active.build(case)
        full,diagnostics=nonimpulse.full_reference(model,u)
        require(type(row) is dict and row.get("name")==case.name and row.get("input_sha256")==waveform_sha(u)
                and row.get("reference_diagnostics")==diagnostics,"Active temporal fixture or reference differs.")
        def node(index):return full[:,index-1] if index else np.zeros(len(u))
        target={"node:"+name:(name,"node",node(index)) for name,index in model.node_map.items() if name not in ("0","GND","in")}
        target.update({"capacitor:"+b.name:(b.name,"capacitor",node(b.positive)-node(b.negative)) for b in model.capacitor_branches})
        target.update({"voltage_branch:"+b.name:(b.name,"voltage_branch",full[:,b.row]) for b in model.voltage_branches})
        probes=row.get("probes")
        require(type(probes) is dict and probes.keys()==target.keys() and len(probes)==count,
                "Active temporal probe labels differ.")
        raw={};qualifications=[]
        for j,label in enumerate(sorted(target)):
            name,kind,ref=target[label]
            current=kind=="voltage_branch"
            unit="A/V" if current else "V/V"
            r,js,native=values[offset+j]
            require(waveform_sha(ref)==waveform_sha(r),"Active temporal unreduced reference trace differs.")
            require(abs(native).max()<=np.finfo(np.float32).max
                    and waveform_sha(native)==waveform_sha(native.astype(np.float32).astype(float)),
                    "Active temporal native trace contains non-binary32 values.")
            kernel=reduce_independent_storage(model,name,probe=kind,equilibrate=True)
            source=two_word_source(kernel,ordered=True)
            p=probes[label]
            require(type(p) is dict and p.get("unit")==unit and p.get("source_sha256")==sha256(source.encode()).hexdigest()
                    and sha(p.get("js_identity")),"Active temporal source or unit identity differs.")
            native_identity(p.get("native_identity"))
            ref_w=peak_witness(js,ref,unit=unit);wave=peak_witness(js,native,unit=unit)
            require(p.get("js_reference")==ref_w and p.get("native_waveform")==wave
                    and p.get("reference_terminal")==float(ref[-1]) and p.get("js_terminal")==float(js[-1])
                    and p.get("native_terminal")==float(native[-1]),"Active temporal peak or terminal witness differs.")
            js_ok=bool(np.allclose(js,ref,atol=audit.CURRENT_ATOL if current else audit.ATOL,rtol=audit.RTOL) and abs(js[-1])<=1e-10)
            cpp_ok=bool(wave["peak_abs"]<=(audit.NATIVE_WAVEFORM_A if current else audit.NATIVE_WAVEFORM_V) and abs(native[-1])<=1e-8)
            require(p.get("js_passed") is js_ok and p.get("native_passed") is cpp_ok,"Active temporal individual flag differs.")
            flags.append((js_ok,cpp_ok));qualifications.append(js_ok and cpp_ok)
            raw[label]={"reference":r,"js":js,"native":native,"unit":unit}
        offset+=count
        relations=time_study.check_relations(case,u,raw,allow_active=True)
        require(row.get("relations")==relations,"Active temporal graph conservation differs.")
        controlled=next(part for part in case.parts if part.kind in ("E","O"))
        controlled_label="voltage_branch:"+controlled.name
        controls={}
        for label in ("voltage_branch:VIN","capacitor:"+model.capacitor_branches[0].name,controlled_label):
            changed={k:dict(p) for k,p in raw.items()}
            changed[label]["js"]=-changed[label]["js"]
            controls[label]=not time_study.check_relations(case,u,changed,allow_active=True)["js"]["passed"]
        label="node:"+(controlled.nodes[2] if controlled.kind=="O" else controlled.nodes[0])
        changed={k:dict(p) for k,p in raw.items()}
        changed[label]["js"]=-changed[label]["js"]
        controls["constraint:"+controlled_label+":"+label]=not time_study.check_relations(
            case,u,changed,allow_active=True)["js"]["constitutive"][controlled_label]["passed"]
        require(row.get("controls")==controls,"Active temporal negative controls differ.")
        coherent=all(p["passed"] for p in relations.values())
        coherence.append(coherent);control_counts.append(sum(controls.values()))
        ok=all(qualifications) and coherent and all(controls.values())
        require(row.get("status")==("passed" if ok else "incomplete"),"Active temporal case status differs.")
        complete.append(ok)
    require(offset==PROBES,"Active temporal trace denominator differs.")
    status="passed" if all(complete) else "incomplete"
    require(report.get("status")==status,"Active temporal population status differs.")
    prior_matches=compare_prior(report,prior) if prior is not None else 0
    if remeasure:
        retained=[]
        replay=study.run(retain=retained)
        generated=study.trace_payload(retained)
        replay.update(trace_format=study.TRACE_FORMAT,trace_payload_bytes=len(generated),trace_payload_sha256=sha256(generated).hexdigest())
        require(generated==payload and replay==report,"Remeasured active temporal report or traces differ.")
    return {"verified":True,"status":status,"population":len(complete),"fully_qualified":sum(complete),
            "graph_coherent":sum(coherence),"controls_detected":sum(control_counts),
            "js_qualified":sum(f[0] for f in flags),"native_qualified":sum(f[1] for f in flags),
            "traces":PROBES*3,"trace_bytes":BYTES,"prior_scalar_matches":prior_matches,
            "remeasured":remeasure,"authenticity":"not_verified"}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report",type=Path)
    parser.add_argument("--trace-file",type=Path,required=True)
    parser.add_argument("--prior-nonimpulse",type=Path)
    parser.add_argument("--remeasure",action="store_true")
    args=parser.parse_args()
    try:
        def read(path):
            return json.loads(read_regular(path,1024*1024),object_pairs_hook=unique_object,parse_constant=invalid_constant)
        prior=read(args.prior_nonimpulse) if args.prior_nonimpulse is not None else None
        print(json.dumps(verify(read(args.report),read_regular(args.trace_file,BYTES),
                                remeasure=args.remeasure,prior=prior),allow_nan=False))
    except (ValueError,TypeError,KeyError,OSError,OverflowError,np.linalg.LinAlgError) as exc:
        parser.exit(1,f"Invalid active temporal conservation receipt: {exc}\n")


if __name__=="__main__":
    main()
