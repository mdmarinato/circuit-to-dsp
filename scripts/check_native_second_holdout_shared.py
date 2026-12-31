"""Shared exact-bit second independent holdout and sustained amplitude stress."""
import argparse
import json
from pathlib import Path
import subprocess

import numpy as np

from scripts import check_native_guard_horizon_holdout as scalar
from scripts import check_native_shared_bits_policy as shared_bits
from scripts import check_native_shared_bits_plugin as abi_numeric
from scripts import check_native_diagnostic_plugin as abi
from scripts import check_native_holdout_spectral_attribution as attribution
from scripts import check_native_bits_policy as policy
from scripts import check_native_holdout_bits as bits
from scripts import check_native_holdout_output_feedback as output
from scripts import check_native_adaptive_holdout as holdout
from scripts import check_native_shared_observations as shared
from scripts import check_native_quantization_feedback as feedback
from scripts import check_native_physical_state_precision as physical
from scripts import check_native_polyphase_host as native
from scripts import check_oversampled_host_fidelity as direct
from scripts import check_nominal_rate_fidelity as rates
from scripts import check_polyphase_host_fidelity as poly

SCALAR_SHA="f57f3825ef60482f6328c348fc7230731112188ab1012cd4aa52577e11df1c26"
SUSTAINED=("multitone_0.8","multitone_0.08")


def load_prior(plan_path,scalar_path):
    prior=attribution.exact_report(scalar_path,SCALAR_SHA)
    if prior["status"]!="measured" or prior["plan_sha256"]!=scalar.PLAN_SHA:raise ValueError("Frozen scalar cohort incomplete.")
    plans=scalar.load_plan(plan_path)
    rows=[]
    for case,p,r in zip(scalar.planner.population(),plans["networks"],prior["rows"],strict=True):
        if case.name!=r["network"] or p["selection"]!=r["selection"] or [o["output"] for o in r["outputs"]]!=list(case.outputs):
            raise ValueError("Frozen scalar identity changed.")
        if (r["status"]=="prediction_refused")!=(p["selection"] is None):
            raise ValueError("Frozen guard disposition changed.")
        rows.append((case,p,r))
    return rows


def new_inputs():
    all_stimuli=abi.stimuli(1)
    return {kind:all_stimuli[kind][0].astype(float) for kind in SUSTAINED}


def sum_stimulus(traces,obs,kind,x,rate):
    count=len(obs);wire=poly.decimate(poly.interpolate(x,rate//48000),rate//48000)
    result={}
    for label in ("J","C","S","N"):
        bound=count*(physical.JS_REFERENCE_LIMIT+(native.NATIVE_WAVEFORM_V if label=="N" else 0.))
        total=np.sum([traces[o][kind][label] for o in obs],axis=0)
        omitted=total-traces[obs[-1]][kind][label]
        error=poly.peak(total,wire);negative=poly.peak(omitted,wire)
        result[label]={"error":error,"omission_error":negative,"bound":bound,"sum_sha256":direct.trace_hash(total),
                       "qualified":bool(error<=bound and negative>bound)}
    return {"rows":result,"qualified":all(result[k]["qualified"] for k in ("C","S","N")),
            "original_reference_qualified":all(result[k]["qualified"] for k in ("J","C","N"))}


def measured_references(case,rate,mode,inputs,source,previous,reference):
    f,_,_=reference;count=len(case.outputs);factor=rate//48000
    all_refs={};new_precision={};compiled=None
    for kind,x in inputs.items():
        c,ch=shared.shared_js_render(source,x,factor,count)
        if compiled and compiled!=ch:raise ValueError("Shared JS compiler identity changed.")
        compiled=ch;all_refs[kind]={};new_precision[kind]={}
        for i,o in enumerate(case.outputs):
            j,_=native.js_render(rates.diagnostic_source(case,o,rate,mode),x,factor)
            s,_=native.js_render(holdout.reference_source(case,o,rate,mode),x,factor)
            js={"J":j,"C":c[i],"S":s}
            hashes={k:direct.trace_hash(v) for k,v in js.items()}
            if kind in SUSTAINED:
                candidate,_=native.js_render(feedback.shaped_source(case,o,rate,mode,"all"),x,factor)
                if direct.trace_hash(candidate)!=hashes["C"]:raise ValueError("New shared candidate differs from scalar.")
                prec,_=scalar.precision_reference(case,o,rate,mode,"nonimpulse",x,js,f)
                new_precision[kind][o]=prec
            else:
                if hashes!=previous["outputs"][i]["reference_hashes"][kind]:
                    raise ValueError("Frozen scalar reference hashes differ.")
            all_refs[kind][o]=js
    return all_refs,new_precision,compiled


def scalar_sustained(case,rate,mode,inputs,previous):
    factor=rate//48000;result={}
    for i,o in enumerate(case.outputs):
        source=feedback.shaped_source(case,o,rate,mode,"all")
        result[o]={};first=None
        for variant in dict.fromkeys(policy.choice(o,s) for s in policy.STRATEGIES):
            data={}
            with native.native_executable(source,rate,harness=bits.bit_harness(variant,factor)) as (exe,identity):
                frozen=previous["outputs"][i]["variants"][variant]["identity"]
                if identity!=frozen:raise ValueError("New scalar native identity differs from frozen cohort.")
                if first is not None and any(identity[k]!=first[k] for k in ("source_sha256","generated_cpp_sha256","generated_header_sha256","compiler")):
                    raise ValueError("New scalar output-only filter changed source.")
                if first is None:first=identity
                for kind in SUSTAINED:
                    a,d,e,b=bits.capture(exe,inputs[kind]);bits.require_replay(variant,d,b)
                    wit=policy.compare_witness(a,d,e,b,None)
                    if variant!="baseline" and wit["pre_output_sha256"]!=result[o]["baseline"][kind]["pre_output_sha256"]:
                        raise ValueError("New scalar pre-output sums differ.")
                    data[kind]=wit
            result[o][variant]=data
    return result


def capture_state(exe,x,factor,count,whole):
    blocks=direct.partition(len(x))
    part=shared_bits.capture(exe,x,factor,count,blocks)
    fresh=shared_bits.capture(exe,x,factor,count)
    negative=shared_bits.capture(exe,x,factor,count,blocks,True)
    partition_equal=shared_bits.equal_capture(whole,part);fresh_equal=shared_bits.equal_capture(whole,fresh)
    return {"partition_equal":partition_equal,"fresh_equal":fresh_equal,
            "negative":negative,"qualified":partition_equal and fresh_equal}


def measure(case,plan,previous):
    if plan["selection"] is None:
        return {"network":case.name,"status":"prediction_refused","selection":None,"outputs":previous["outputs"]}
    rate,mode=plan["selection"];factor=rate//48000;count=len(case.outputs)
    if case.outputs[0]!="C":raise ValueError("Frozen capacitor lane differs.")
    reference=direct.nominal_reference(case)
    if scalar.planner.ref_hashes(reference)!=plan["reference"]:raise ValueError("Frozen nominal reference changed.")
    f,refs,ratios=reference
    inputs={**scalar.inputs_for(plan),**new_inputs()}
    source=shared.shared_source(case,rate,mode)
    all_refs,new_precision,ch=measured_references(case,rate,mode,inputs,source,previous,reference)
    new_scalar=scalar_sustained(case,rate,mode,inputs,previous)
    strategies={};baseline=None;first=None
    for strategy in policy.STRATEGIES:
        raw={};state={}
        with native.native_executable(source,rate,harness=shared_bits.shared_bit_harness(factor,count,strategy)) as (exe,identity):
            if first is not None and any(identity[k]!=first[k] for k in ("source_sha256","generated_cpp_sha256","generated_header_sha256","compiler")):
                raise ValueError("Shared output-only variant changed source.")
            if first is None:first=identity
            for kind,x in inputs.items():
                raw[kind]=shared_bits.capture(exe,x,factor,count)
                if kind in ("nonimpulse",*SUSTAINED):
                    state[kind]=capture_state(exe,x,factor,count,raw[kind])
        if strategy=="baseline":baseline=raw
        lanes=[];sum_traces={}
        for i,o in enumerate(case.outputs):
            variant=policy.choice(o,strategy);pr=previous["outputs"][i]["variants"][variant]
            lane={"output":o,"variant":variant,"short_qualified":pr["short_qualified"],
                "selected_qualified":pr["selected_qualified"],"extended_impulse_qualified":pr["extended_impulse_qualified"],
                "short_original_reference_qualified":pr["short_original_reference_qualified"],
                "selected_original_reference_qualified":pr["selected_original_reference_qualified"],"stimuli":{}}
            sum_traces[o]={}
            for kind,x in inputs.items():
                a,d,e,b=raw[kind][i]
                exp=new_scalar[o][variant][kind] if kind in SUSTAINED else pr["stimuli"][kind]["witnesses"]
                wit=policy.compare_witness(a,d,e,b,exp)
                if not np.array_equal(d,baseline[kind][i][1]):raise ValueError("Shared upstream pre-output sums changed.")
                bits.require_replay(variant,d,b)
                permuted=bits.bits_hash(raw[kind][(i+1)%count][3])!=wit["bits_le_sha256"]
                mutant=b.copy();mutant[int(np.argmax(abs(e)))]^=np.uint32(0x80000000)
                sign_refused=bits.bits_hash(mutant)!=wit["bits_le_sha256"]
                if not permuted or not sign_refused:raise ValueError("Lane identity mutation escaped detection.")
                control=bits.corrupted_bits_control(variant,a,d,b)
                js=all_refs[kind][o]
                m=abi_numeric.numerical(e,js,kind,case,o,rate,mode,f,refs)
                row={"witnesses":wit,"reference_sha256":{k:direct.trace_hash(v) for k,v in js.items()},
                    "permuted_refused":permuted,"sign_refused":sign_refused,"bit_negative":control}
                if kind in state:
                    st=state[kind]
                    delta=poly.peak(e,st["negative"][i][2])
                    row["state"]={"partition_equal":st["partition_equal"],"fresh_equal":st["fresh_equal"],
                                  "negative_difference":delta,"qualified":bool(st["qualified"] and delta>1e-6)}
                    if kind=="nonimpulse" and row["state"]!=pr["state"]:
                        raise ValueError("Frozen scalar reset/partition/fresh witness differs.")
                if kind in SUSTAINED:
                    prec=new_precision[kind][o]
                    row.update(numeric=m,precision=prec,
                        qualified=bool(abi_numeric.gate(m,"diagnostic") and prec["precision_ok"] and row["state"]["qualified"]),
                        original_reference_qualified=bool(abi_numeric.gate(m,"original") and prec["precision_ok"] and row["state"]["qualified"]))
                else:
                    if m!=pr["stimuli"][kind]["exact"]:raise ValueError("Frozen scalar numeric metrics changed.")
                    row["numeric_exact"]=True
                lane["stimuli"][kind]=row
                sum_traces[o][kind]={**js,"N":e}
            lanes.append(lane)
        sums={k:sum_stimulus(sum_traces,case.outputs,k,x,rate) for k,x in inputs.items()}
        pert={k:scalar.perturbed_control(case,sum_traces,k,x,rate,mode) for k,x in inputs.items()}
        for kind in scalar.inputs_for(plan):
            if sums[kind]!=previous["strategies"][strategy]["conservation"][kind] or pert[kind]!=previous["strategies"][strategy]["perturbation"][kind]:
                raise ValueError("Frozen scalar conservation or perturbation receipt changed.")
        sustained_gate={k:bool(all(l["stimuli"][k]["qualified"] for l in lanes) and sums[k]["qualified"] and pert[k]["negative_refused"]) for k in SUSTAINED}
        calls={k:len(x)*factor for k,x in inputs.items()}
        strategies[strategy]={"identity":identity,"outputs":lanes,"conservation":sums,"perturbation":pert,
            "short_qualified":previous["strategies"][strategy]["short_qualified"],
            "selected_qualified":previous["strategies"][strategy]["selected_qualified"],
            "sustained_deck_qualified":sustained_gate,"calls":calls,"scalar_calls":{k:v*count for k,v in calls.items()}}
    return {"network":case.name,"status":"measured","selection":plan["selection"],"horizon":plan["horizon"],
            "js_compiler_sha256":ch,"strategies":strategies,"structural_fir_multiplies_per_base_frame":
            {"scalar":2*count*len(direct.taps(factor)),"shared":(count+1)*len(direct.taps(factor))}}


def run(plan,prior):
    rows=[]
    for c,p,r in load_prior(plan,prior):
        try:row=measure(c,p,r)
        except (ValueError,RuntimeError,OSError,subprocess.SubprocessError,np.linalg.LinAlgError) as exc:
            row={"network":c.name,"status":"blocked","reason":str(exc),"selection":p["selection"]}
        rows.append(row)
    summary={}
    for s in policy.STRATEGIES:
        measured=[n["strategies"][s] for n in rows if n["status"]=="measured"]
        lanes=[o for n in measured for o in n["outputs"]]
        summary[s]={"original_horizon_qualified":sum(o["short_qualified"] for o in lanes),
            "selected_horizon_qualified":sum(o["selected_qualified"] for o in lanes),
            "sustained_lane_stimuli":sum(len(SUSTAINED) for o in lanes),
            "sustained_lane_qualified":sum(o["stimuli"][k]["qualified"] for o in lanes for k in SUSTAINED),
            "sustained_deck_stimuli":sum(len(SUSTAINED) for n in measured),
            "sustained_deck_qualified":sum(n["sustained_deck_qualified"][k] for n in measured for k in SUSTAINED)}
    return {"scope":"shared second independent holdout; new sustained diagnostic only","prior_sha256":SCALAR_SHA,
            "status":"measured" if all(n["status"] in ("measured","prediction_refused") for n in rows) else "incomplete",
            "rows":rows,"summary":summary}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--plan",type=Path,required=True);p.add_argument("--prior",type=Path,required=True)
    a=p.parse_args();r=run(a.plan,a.prior);print(json.dumps(r,indent=2,allow_nan=False));raise SystemExit(0 if r["status"]=="measured" else 1)
