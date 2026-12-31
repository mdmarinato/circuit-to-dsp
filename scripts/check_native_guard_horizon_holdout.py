"""Actual scalar-bit evaluation of the frozen second independent holdout."""
import argparse
import json
from pathlib import Path
import subprocess

import numpy as np

from scripts import plan_native_guard_horizon_holdout as planner
from scripts import check_native_holdout_spectral_attribution as attribution
from scripts import check_native_holdout_bits as bits
from scripts import check_native_bits_policy as policy
from scripts import check_native_holdout_output_feedback as output
from scripts import check_native_adaptive_holdout as holdout
from scripts import check_native_quantization_feedback as feedback
from scripts import check_native_physical_state_precision as physical
from scripts import check_native_polyphase_host as native
from scripts import check_nominal_rate_fidelity as rates
from scripts import check_oversampled_host_fidelity as direct
from scripts import check_polyphase_host_fidelity as poly

PLAN_SHA="2c84acf5972c22044349cd9226247bc013766d9a9640888616ce71b46cd19d96"


def load_plan(path):
    raw=attribution.exact_report(path,PLAN_SHA)
    if raw["status"]!="measured" or [n["network"] for n in raw["networks"]]!=[c.name for c in planner.population()]:
        raise ValueError("Frozen plan incomplete.")
    if planner.run()!=raw:raise ValueError("Full prediction plan did not replay exactly.")
    return raw


def inputs_for(plan):
    x=np.zeros(direct.IMPULSE_SAMPLES);x[0]=1.
    inputs={"impulse":x,"nonimpulse":direct.series_nonimpulse_stimulus()}
    if plan["horizon"]["selected_samples"]>len(x):
        y=np.zeros(plan["horizon"]["selected_samples"]);y[0]=1.;inputs["extended"]=y
    return inputs


def precision_reference(case,obs,rate,mode,kind,x,js,f):
    factor=rate//48000
    high=poly.interpolate(x,factor)
    a=holdout.decimal_trace(high,case,obs,rate,mode,70)
    b=holdout.decimal_trace(high,case,obs,rate,mode,90)
    da=holdout.extended_decimate(a,factor);db=holdout.extended_decimate(b,factor)
    convergence=max(float(np.max(abs(a-b))),float(np.max(abs(da-db))))
    error=float(np.max(abs(np.asarray(js["S"],dtype=np.longdouble)-da)))
    ref={"decimal_repeat":convergence,"S_minus_D":error,
         "D_sha256":direct.trace_hash(da),"high_sha256":direct.trace_hash(high),
         "D_high_sha256":direct.trace_hash(a),"precision_ok":bool(convergence<=1e-13 and error<=physical.JS_REFERENCE_LIMIT)}
    if kind!="nonimpulse":
        theory=direct.multirate_theory(case,obs,f,factor,mode)
        metrics=rates.errors(direct.dtft(np.asarray(da,dtype=float),f,48000),theory)
        amplitude=float(np.max(abs(da[-256:])))
        ref.update(D_frequency_errors=metrics,D_tail=amplitude,
                   spectral_ok=bool(rates.within_implementation_limits(metrics) and amplitude<=direct.TAIL_LIMIT))
    return ref,(high,a,da)


def qualification(m,prec,prefix):
    return bool(m[prefix+"_waveform_ok"] and m.get(prefix+"_frequency_ok",True)
                and m.get("nominal_ok",True) and prec["precision_ok"] and prec.get("spectral_ok",True))


def measure_output(case,obs,rate,mode,inputs,reference):
    factor=rate//48000;f,refs,ratios=reference
    if ratios[obs]>1:raise ValueError("Independent nominal reference refused.")
    source=feedback.shaped_source(case,obs,rate,mode,"all")
    old=rates.diagnostic_source(case,obs,rate,mode);stable=holdout.reference_source(case,obs,rate,mode)
    js={};precision={};ref_raw={};compilers={}
    for kind,x in inputs.items():
        js[kind]={}
        for k,src in (("J",old),("C",source),("S",stable)):
            trace,ch=native.js_render(src,x,factor)
            if k in compilers and ch!=compilers[k]:raise ValueError("Compiled JS identity changed.")
            compilers[k]=ch;js[kind][k]=trace
        precision[kind],ref_raw[kind]=precision_reference(case,obs,rate,mode,kind,x,js[kind],f)
    ref_prefix={}
    if "extended" in inputs:
        ref_prefix={k:direct.trace_hash(v)==direct.trace_hash(js["extended"][k][:len(v)]) for k,v in js["impulse"].items()}
        for k,v,w in zip(("high","D_high","D"),ref_raw["impulse"],ref_raw["extended"],strict=True):
            ref_prefix[k]=bool(np.array_equal(v,w[:len(v)]))
    variants=tuple(dict.fromkeys(policy.choice(obs,s) for s in policy.STRATEGIES))
    captures={};reports={};first_identity=None
    for variant in variants:
        raw={};metrics={}
        with native.native_executable(source,rate,harness=bits.bit_harness(variant,factor)) as (exe,identity):
            if first_identity is not None and any(identity[k]!=first_identity[k] for k in ("source_sha256","generated_cpp_sha256","generated_header_sha256","compiler")):
                raise ValueError("Output-only variant changed native upstream source.")
            if first_identity is None:first_identity=identity
            for kind,x in inputs.items():
                a,d,e,b=bits.capture(exe,x);raw[kind]=(a,d,e,b)
                if variant!="baseline" and not np.array_equal(d,captures["baseline"][kind][1]):
                    raise ValueError("Output policy changed upstream pre-output sums.")
                bits.require_replay(variant,d,b)
                witness=policy.compare_witness(a,d,e,b,None)
                actual=output.candidate_metrics(e,js[kind],"nonimpulse" if kind=="nonimpulse" else "impulse",case,obs,{"rate":rate,"mode":mode},refs,f)
                decimal=output.candidate_metrics(a,js[kind],"nonimpulse" if kind=="nonimpulse" else "impulse",case,obs,{"rate":rate,"mode":mode},refs,f)
                metrics[kind]={"witnesses":witness,"bit_negative":bits.corrupted_bits_control(variant,a,d,b),
                    "exact":actual,"decimal":decimal,
                    "diagnostic_qualified":qualification(actual,precision[kind],"diagnostic"),
                    "original_reference_qualified":qualification(actual,precision[kind],"original")}
            x=inputs["nonimpulse"];whole=raw["nonimpulse"];blocks=direct.partition(len(x))
            partition=bits.capture(exe,x,blocks);fresh=bits.capture(exe,x);negative=bits.capture(exe,x,blocks,True)
            state={"partition_equal":all(np.array_equal(v,w) for v,w in zip(whole,partition,strict=True)),
                   "fresh_equal":all(np.array_equal(v,w) for v,w in zip(whole,fresh,strict=True)),
                   "negative_difference":poly.peak(whole[2],negative[2])}
            state["qualified"]=bool(state["partition_equal"] and state["fresh_equal"] and state["negative_difference"]>1e-6)
        prefix={}
        if "extended" in inputs:
            prefix={**ref_prefix,**{k:bool(np.array_equal(v,w[:len(v)])) for k,v,w in
                                   zip(("A","D_pre","E","bits"),raw["impulse"],raw["extended"],strict=True)}}
        selected="extended" if "extended" in inputs else "impulse"
        short=bool(state["qualified"] and all(metrics[k]["diagnostic_qualified"] for k in ("impulse","nonimpulse")))
        chosen=bool(state["qualified"] and all(metrics[k]["diagnostic_qualified"] for k in (selected,"nonimpulse")) and all(prefix.values()))
        short_j=bool(state["qualified"] and all(metrics[k]["original_reference_qualified"] for k in ("impulse","nonimpulse")))
        chosen_j=bool(state["qualified"] and all(metrics[k]["original_reference_qualified"] for k in (selected,"nonimpulse")) and all(prefix.values()))
        reports[variant]={"identity":identity,"stimuli":metrics,"state":state,"extended_prefix":prefix,
                          "short_qualified":short,"selected_qualified":chosen,
                          "short_original_reference_qualified":short_j,"selected_original_reference_qualified":chosen_j,
                          "extended_impulse_qualified":bool(metrics["extended"]["diagnostic_qualified"] and all(prefix.values())) if prefix else None}
        captures[variant]=raw
    traces={s:{k:{**js[k],"N":captures[policy.choice(obs,s)][k][2]} for k in inputs} for s in policy.STRATEGIES}
    return {"output":obs,"status":"measured","js_compilers":compilers,"precision":precision,"reference_hashes":
            {k:{label:direct.trace_hash(v) for label,v in j.items()} for k,j in js.items()},
            "strategy_modes":{s:policy.choice(obs,s) for s in policy.STRATEGIES},"variants":reports},traces


def perturbed_control(case,traces,kind,x,rate,mode):
    count=len(case.outputs);bound=count*physical.JS_REFERENCE_LIMIT
    factor=rate//48000;wire=poly.decimate(poly.interpolate(x,factor),factor)
    last=case.outputs[-1]
    mutated,_=native.js_render(holdout.reference_source(case,last,rate,mode,perturbed=True),x,factor)
    omitted=np.sum([traces[o][kind]["S"] for o in case.outputs[:-1]],axis=0)
    error=poly.peak(omitted+mutated,wire)
    return {"error":error,"bound":bound,"negative_refused":error>bound,"mutated_sha256":direct.trace_hash(mutated)}


def measure_deck(case,plan):
    if plan["selection"] is None:
        return {"network":case.name,"status":"prediction_refused","selection":None,
                "outputs":[{"output":o,"status":"prediction_refused","reason":"No common nominal and physical-guard feasible pair."} for o in case.outputs]}
    rate,mode=plan["selection"];reference=direct.nominal_reference(case)
    if planner.ref_hashes(reference)!=plan["reference"]:raise ValueError("Frozen nominal reference changed.")
    inputs=inputs_for(plan);outputs=[];traces={s:{} for s in policy.STRATEGIES}
    for obs in case.outputs:
        try:
            row,t=measure_output(case,obs,rate,mode,inputs,reference)
            for strategy in policy.STRATEGIES:traces[strategy][obs]=t[strategy]
        except (ValueError,RuntimeError,OSError,subprocess.SubprocessError,np.linalg.LinAlgError) as exc:
            row={"output":obs,"status":"blocked","reason":str(exc)}
        outputs.append(row)
    result={}
    for strategy in policy.STRATEGIES:
        if set(traces[strategy])!=set(case.outputs):
            result[strategy]={"status":"incomplete","short_qualified":False,"selected_qualified":False}
            continue
        sums={k:policy.sum_witness(traces[strategy],case.outputs,k,rate) for k in inputs}
        negatives={k:perturbed_control(case,traces[strategy],k,x,rate,mode) for k,x in inputs.items()}
        variants=[r["variants"][policy.choice(r["output"],strategy)] for r in outputs]
        selected="extended" if "extended" in inputs else "impulse"
        result[strategy]={"status":"measured","conservation":sums,"perturbation":negatives,
            "short_qualified":bool(all(v["short_qualified"] for v in variants) and all(sums[k]["qualified"] and negatives[k]["negative_refused"] for k in ("impulse","nonimpulse"))),
            "selected_qualified":bool(all(v["selected_qualified"] for v in variants) and all(sums[k]["qualified"] and negatives[k]["negative_refused"] for k in (selected,"nonimpulse"))),
            "short_original_reference_qualified":bool(all(v["short_original_reference_qualified"] for v in variants) and all(sums[k]["original_reference_qualified"] and negatives[k]["negative_refused"] for k in ("impulse","nonimpulse"))),
            "selected_original_reference_qualified":bool(all(v["selected_original_reference_qualified"] for v in variants) and all(sums[k]["original_reference_qualified"] and negatives[k]["negative_refused"] for k in (selected,"nonimpulse")))}
    return {"network":case.name,"selection":plan["selection"],"horizon":plan["horizon"],
            "status":"measured" if all(o["status"]=="measured" for o in outputs) else "incomplete",
            "outputs":outputs,"strategies":result}


def run(path):
    plans=load_plan(path);rows=[]
    for case,plan in zip(planner.population(),plans["networks"],strict=True):
        try:row=measure_deck(case,plan)
        except (ValueError,RuntimeError,OSError,subprocess.SubprocessError,np.linalg.LinAlgError) as exc:
            row={"network":case.name,"selection":plan["selection"],"status":"blocked","reason":str(exc),
                 "outputs":[{"output":o,"status":"blocked","reason":str(exc)} for o in case.outputs]}
        rows.append(row)
    summary={}
    for strategy in policy.STRATEGIES:
        obs=[o["variants"][policy.choice(o["output"],strategy)] for n in rows for o in n["outputs"] if o["status"]=="measured"]
        summary[strategy]={"short_qualified":sum(v["short_qualified"] for v in obs),
             "selected_qualified":sum(v["selected_qualified"] for v in obs),"extended_impulse_qualified":sum(v["extended_impulse_qualified"] is True for v in obs),
             "short_original_reference_qualified":sum(v["short_original_reference_qualified"] for v in obs),
             "selected_original_reference_qualified":sum(v["selected_original_reference_qualified"] for v in obs),
             "short_decks_qualified":sum(n.get("strategies",{}).get(strategy,{}).get("short_qualified",False) for n in rows),
             "selected_decks_qualified":sum(n.get("strategies",{}).get(strategy,{}).get("selected_qualified",False) for n in rows)}
    return {"scope":"second independent exact-bit holdout; predicted guards and original horizons retained",
            "plan_sha256":PLAN_SHA,"status":"measured" if all(n["status"] in ("measured","prediction_refused") for n in rows) else "incomplete",
            "rows":rows,"summary":summary}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--plan",required=True,type=Path);a=p.parse_args()
    r=run(a.plan);print(json.dumps(r,indent=2,allow_nan=False));raise SystemExit(0 if r["status"]=="measured" else 1)
