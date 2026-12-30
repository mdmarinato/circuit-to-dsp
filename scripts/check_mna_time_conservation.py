"""Discrete-time passive graph conservation, independent of reduced state coordinates."""
import argparse
import json
from pathlib import Path
import subprocess
from hashlib import sha256

import numpy as np

from circuit2vult.vultgen.linear_kernel import reduce_independent_storage,balance_lc_kernel
from circuit2vult.vultgen.linear_two_word import two_word_source
from scripts import check_mna_active_conservation as active
from scripts import check_mna_active_nonimpulse as nonimpulse
from scripts import check_mna_ordered_rc as rc
from scripts import check_mna_reduction as audit
from scripts import check_mna_series_variants as rlc
from scripts.check_mna_native_render import series_nonimpulse_stimulus
from scripts.mna_waveform_receipt import peak_witness,waveform_sha

RC=tuple(rc.POPULATION[i] for i in (0,3,5))
RLC=((rlc.STRATA[0],rlc.ORDERS[0]),(rlc.STRATA[2],rlc.ORDERS[1]),(rlc.STRATA[3],rlc.ORDERS[2]))


def series_case(stratum,order):
    v={"R":stratum.resistance,"L":stratum.inductance,"C":stratum.capacitance}
    nodes=("in","a","out","0")
    return active.Case(stratum.name+"-"+"".join(order),(active.VIN,*(
        active.Part(kind+"1",kind,(nodes[i],nodes[i+1]),v[kind]) for i,kind in enumerate(order))))


def previous(x):
    return np.r_[0.,x[:-1]]


def paired(x):
    return x+previous(x)


def difference(x):
    return x-previous(x)


def _metrics(residual,limit):
    return active.metrics(residual,limit)


def check_relations(case,u,probes,*,allow_active=False):
    """Independent graph relation reconstruction. Inputs are complete sample vectors."""
    u=np.asarray(u,dtype=float)
    nodes=sorted({n for p in case.parts for n in p.nodes if n!="0"})
    zeros=np.zeros_like(u)
    for record in probes.values():
        for key in ("reference","js","native"):
            if np.asarray(record[key]).shape!=u.shape or not np.isfinite(record[key]).all():
                raise ValueError("Incomplete temporal graph measurement.")
    def voltage(node,target):
        return zeros if node=="0" else u if node=="in" else probes["node:"+node][target]
    def bound(label,target):
        p=probes[label]
        current=p["unit"]=="A/V"
        atol=audit.CURRENT_ATOL if current else audit.ATOL
        limit=audit.NATIVE_WAVEFORM_A if current else audit.NATIVE_WAVEFORM_V
        if target=="reference":return zeros
        return atol+audit.RTOL*abs(p["reference"])+(limit if target=="native" else 0.)
    def vb(node,target):
        return zeros if node in ("0","in") else bound("node:"+node,target)
    results={}
    reference_kcl={}
    reference_rel={}
    for target in ("reference","js","native"):
        kcl={n:zeros.copy() for n in nodes};scale={n:zeros.copy() for n in nodes};bud={n:zeros.copy() for n in nodes}
        relations={}
        for part in case.parts:
            a,b=(part.nodes[0],"0") if part.kind=="O" and allow_active else part.nodes[:2]
            va,vb_value=voltage(a,target),voltage(b,target)
            drop=va-vb_value
            error=vb(a,target)+vb(b,target)
            relation=None
            if part.kind=="R":
                i=paired(drop)/part.value
                budget=paired(error)/part.value
            elif part.kind=="C":
                label="capacitor:"+part.name
                cap=probes[label][target]
                i=2*audit.FS*part.value*difference(cap)
                budget=2*audit.FS*part.value*paired(bound(label,target))
                relation=drop-cap
                rel_scale=abs(va)+abs(vb_value)+abs(cap)
                rel_budget=error+bound(label,target)
            elif part.kind=="L":
                label="inductor:"+part.name
                current=probes[label][target]
                i=paired(current)
                budget=paired(bound(label,target))
                relation=paired(drop)-2*audit.FS*part.value*difference(current)
                rel_scale=paired(abs(va)+abs(vb_value))+2*audit.FS*part.value*paired(abs(current))
                rel_budget=paired(error)+2*audit.FS*part.value*paired(bound(label,target))
            elif part.kind=="V" or allow_active and part.kind in ("E","O"):
                label="voltage_branch:"+part.name
                i=paired(probes[label][target])
                budget=paired(bound(label,target))
                if part.kind=="V":
                    relation=drop-u
                    rel_scale=abs(drop)+abs(u)
                    rel_budget=error
                elif part.kind=="E":
                    cp,cn=part.nodes[2:]
                    control=voltage(cp,target)-voltage(cn,target)
                    relation=drop-part.value*control
                    rel_scale=abs(drop)+abs(part.value)*(abs(voltage(cp,target))+abs(voltage(cn,target)))
                    rel_budget=error+abs(part.value)*(vb(cp,target)+vb(cn,target))
                else:
                    _,minus,plus=part.nodes
                    relation=voltage(plus,target)-voltage(minus,target)
                    rel_scale=abs(voltage(plus,target))+abs(voltage(minus,target))
                    rel_budget=vb(plus,target)+vb(minus,target)
            else:raise ValueError("Temporal study accepts passive RLC and VIN only unless active mode is explicit.")
            for node,sign in ((a,1),(b,-1)):
                if node in kcl:
                    kcl[node]+=sign*i;scale[node]+=abs(i);bud[node]+=budget
            if relation is not None:
                if target=="reference":
                    reference_rel[label]=abs(relation)
                    limit=audit.ATOL+audit.RTOL*rel_scale
                else:limit=reference_rel[label]+rel_budget
                relations[label]=_metrics(relation,limit)
        if target=="reference":
            reference_kcl={n:abs(v) for n,v in kcl.items()}
        checks={n:_metrics(v,audit.CURRENT_ATOL+audit.RTOL*scale[n] if target=="reference"
                           else reference_kcl[n]+bud[n]) for n,v in kcl.items()}
        results[target]={"kcl":checks,"constitutive":relations,
                         "passed":all(x["passed"] for x in (*checks.values(),*relations.values()))}
    return results


def measure(case,model,*,retain=None,allow_active=False):
    u=series_nonimpulse_stimulus()
    full,diagnostics=nonimpulse.full_reference(model,u)
    def node(index):return full[:,index-1] if index else np.zeros(len(u))
    targets=[("node:"+name,name,"node",node(index)) for name,index in model.node_map.items() if name not in ("0","GND","in")]
    targets.extend(("capacitor:"+b.name,b.name,"capacitor",node(b.positive)-node(b.negative)) for b in model.capacitor_branches)
    targets.extend(("inductor:"+b.name,b.name,"inductor",full[:,b.row]) for b in model.inductor_branches)
    targets.extend(("voltage_branch:"+b.name,b.name,"voltage_branch",full[:,b.row]) for b in model.voltage_branches)
    raw={};compact={}
    for label,name,kind,ref in targets:
        current=kind in ("inductor","voltage_branch")
        unit="A/V" if current else "V/V"
        kernel=reduce_independent_storage(model,name,probe=kind,equilibrate=allow_active)
        if model.inductor_branches:
            kernel,_=balance_lc_kernel(model,kernel)
        source=two_word_source(kernel,ordered=True)
        js,js_id=audit.render_filter(source,u)
        native,native_id=audit.render_native(source,u)
        native=native.astype(np.float32).astype(float)
        ref_budget=audit.CURRENT_ATOL if current else audit.ATOL
        limit=audit.NATIVE_WAVEFORM_A if current else audit.NATIVE_WAVEFORM_V
        ref_w=peak_witness(js,ref,unit=unit);native_w=peak_witness(js,native,unit=unit)
        js_ok=bool(np.allclose(js,ref,atol=ref_budget,rtol=audit.RTOL) and abs(js[-1])<=1e-10)
        cpp_ok=bool(native_w["peak_abs"]<=limit and abs(native[-1])<=1e-8)
        raw[label]={"reference":ref,"js":js,"native":native,"unit":unit}
        compact[label]={"source_sha256":sha256(source.encode()).hexdigest(),"js_identity":js_id,"native_identity":native_id,
                        "unit":unit,"js_reference":ref_w,"native_waveform":native_w,"js_passed":js_ok,"native_passed":cpp_ok,
                        "reference_terminal":float(ref[-1]),"js_terminal":float(js[-1]),"native_terminal":float(native[-1])}
    relations=check_relations(case,u,raw,allow_active=allow_active)
    # Each negative control flips the polarity of one *independently*
    # measured branch without changing the graph or reference.
    controls={}
    labels=["voltage_branch:VIN",next(k for k in raw if k.startswith("capacitor:"))]
    controlled=next((part for part in case.parts if part.kind in ("E","O")),None) if allow_active else None
    if controlled is not None:
        labels.append("voltage_branch:"+controlled.name)
    for label in labels:
        changed={k:dict(p) for k,p in raw.items()}
        changed[label]["js"]=-changed[label]["js"]
        controls[label]=not check_relations(case,u,changed,allow_active=allow_active)["js"]["passed"]
    if controlled is not None:
        # A change in a separately observed voltage must break the actual
        # controlled-source constitutive relation, not just another node.
        label="node:"+(controlled.nodes[2] if controlled.kind=="O" else controlled.nodes[0])
        changed={k:dict(p) for k,p in raw.items()}
        changed[label]["js"]=-changed[label]["js"]
        relation="voltage_branch:"+controlled.name
        controls["constraint:"+relation+":"+label]=not check_relations(
            case,u,changed,allow_active=True)["js"]["constitutive"][relation]["passed"]
    complete=all(r["passed"] for r in relations.values()) and all(p["js_passed"] and p["native_passed"] for p in compact.values()) and all(controls.values())
    if retain is not None:
        retain.append((case.name,raw))
    return {"name":case.name,"status":"passed" if complete else "incomplete","input_sha256":waveform_sha(u),
            "reference_diagnostics":diagnostics,"probes":compact,"relations":relations,"controls":controls}


def run(*,retain=None):
    rows=[]
    for case in RC:
        try:rows.append(measure(case,active.build(case),retain=retain))
        except (ValueError,OSError,RuntimeError,subprocess.SubprocessError,np.linalg.LinAlgError) as exc:
            rows.append({"name":case.name,"status":"blocked","reason":str(exc)})
    for stratum,order in RLC:
        case=series_case(stratum,order)
        try:
            _,model=audit.checked_rlc_model(rlc.deck(stratum,order))
            # The canonical parser lowercases the branch labels.
            case=active.Case(case.name,tuple(active.Part(p.name if p.kind=="V" else p.name.lower(),p.kind,p.nodes,p.value) for p in case.parts))
            rows.append(measure(case,model,retain=retain))
        except (ValueError,OSError,RuntimeError,subprocess.SubprocessError,np.linalg.LinAlgError) as exc:
            rows.append({"name":case.name,"status":"blocked","reason":str(exc)})
    return {"scope":"passive discrete graph conservation; no product change","population":len(rows),
            "status":"passed" if all(r["status"]=="passed" for r in rows) else "incomplete","cases":rows}


TRACE_FORMAT="case order, sorted probe labels, reference/js/native, float64 little-endian, 4096 samples"


def trace_payload(retained):
    """Encode the fixed population using bounded little-endian samples."""
    if len(retained)!=len(RC)+len(RLC):
        raise ValueError("Cannot emit a complete trace file for a partial study.")
    payload=[]
    for _,probes in retained:
        if len(probes)!=5:
            raise ValueError("Unexpected temporal trace population.")
        for label in sorted(probes):
            for key in ("reference","js","native"):
                data=np.asarray(probes[label][key],dtype="<f8")
                if data.shape!=(4096,) or not np.isfinite(data).all():
                    raise ValueError("Invalid temporal trace.")
                payload.append(data.tobytes())
    return b"".join(payload)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trace-file",type=Path,help="Optional new raw trace file for independent verification")
    args=parser.parse_args()
    retained=[] if args.trace_file else None
    report=run(retain=retained)
    if retained is not None:
        payload=trace_payload(retained)
        with args.trace_file.open("xb") as stream:
            stream.write(payload)
        report["trace_format"]=TRACE_FORMAT
        report["trace_payload_bytes"]=len(payload)
        report["trace_payload_sha256"]=sha256(payload).hexdigest()

    print(json.dumps(report,indent=2,allow_nan=False))
    raise SystemExit(0 if report["status"]=="passed" else 1)


if __name__=="__main__":
    main()
