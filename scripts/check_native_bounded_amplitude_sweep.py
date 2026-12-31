"""New synthetic amplitude stress for fixed bounded carry scalar policy."""
import argparse
import json
from pathlib import Path
import subprocess

import numpy as np

from scripts import check_native_bounded_wider as wider
from scripts import check_native_bounded_output_feedback as bounded
from scripts import check_native_sustained_peak_attribution as peak
from scripts import check_native_second_holdout_shared as sustained
from scripts import check_native_guard_horizon_holdout as scalar
from scripts import check_native_shared_bits_plugin as numeric
from scripts import check_native_spectral_dynamics as spectral
from scripts import check_native_holdout_spectral_attribution as attribution
from scripts import check_native_holdout_bits as bits
from scripts import check_native_bits_policy as policy
from scripts import check_native_adaptive_holdout as holdout
from scripts import check_native_quantization_feedback as feedback
from scripts import check_native_polyphase_host as native
from scripts import check_nominal_rate_fidelity as rates
from scripts import check_oversampled_host_fidelity as direct
from scripts import check_polyphase_host_fidelity as poly

WIDER_SHA="0e56a52afbe3e816861315d8a05d85a3e787aef57d14cafe40b33c8114972a9a"
NAMES=("holdout2_rlc_high_narrow:0","holdout2_rlc_high_broad:0","holdout2_rlc_low_moderate:0","holdout2_rc_high:0")
AMPLITUDES=(.02,.2,.4,1.,1.6,2.)
STRATEGIES=wider.STRATEGIES


def stimuli():
    return {f"multitone_{a:g}":spectral.stimulus(a).astype(np.float32).astype(float) for a in AMPLITUDES}


def load_plan(plan_path,wider_path):
    plan=attribution.exact_report(plan_path,scalar.PLAN_SHA)
    prior=attribution.exact_report(wider_path,WIDER_SHA)
    if plan["status"]!="measured" or prior["status"]!="measured" or prior["bounded_sha256"]!=wider.BOUNDED_SHA:
        raise ValueError("Frozen wider study incomplete.")
    cases={c.name:c for c in scalar.planner.population()};plans={r["network"]:r for r in plan["networks"]}
    rows={r["network"]:r for r in prior["rows"]}
    result=[]
    for name in NAMES:
        c=cases[name];p=plans[name];r=rows[name]
        if p["selection"] is None or r["status"]!="measured" or r["selection"]!=p["selection"]:
            raise ValueError("Frozen stress selection differs.")
        result.append((c,p,r))
    return result


def measure_lane(case,obs,plan,prior,inputs,reference):
    rate,mapping=plan["selection"];factor=rate//48000;mode=policy.choice(obs,"policy");f,refs,_=reference
    src=feedback.shaped_source(case,obs,rate,mapping,"all")
    js={};precision={}
    for kind,x in inputs.items():
        js[kind]={}
        for k,source in (("C",src),("J",rates.diagnostic_source(case,obs,rate,mapping)),
                         ("S",holdout.reference_source(case,obs,rate,mapping))):
            js[kind][k],_=native.js_render(source,x,factor)
        prec,_=scalar.precision_reference(case,obs,rate,mapping,"nonimpulse",x,js[kind],f)
        precision[kind]=prec
    raw_by={};records={};traces={};identity0=None
    frozen=next(o for o in prior["outputs"] if o["output"]==obs)
    for strategy in STRATEGIES:
        constrained=strategy!="unbounded";cap,debt=bounded.VARIANTS[wider.CHOSEN]
        harness=bounded.bounded_harness(mode,factor,cap,debt) if constrained else bits.bit_harness(mode,factor)
        runner=bounded.capture if constrained else bits.capture
        row={};raw={};traces[strategy]={}
        with native.native_executable(src,rate,harness=harness) as (exe,identity):
            if identity!=frozen["variants"][strategy]["identity"]:
                raise ValueError("Native source identity differs from frozen wider study.")
            if identity0 and any(identity[k]!=identity0[k] for k in ("source_sha256","generated_cpp_sha256","generated_header_sha256","compiler")):
                raise ValueError("Bounded policy changed upstream identity.")
            if not identity0:identity0=identity
            for kind,x in inputs.items():
                a=runner(exe,x);raw[kind]=a;dec,d,e,b=a[:4]
                if constrained and d.tobytes()!=raw_by["unbounded"][kind][1].tobytes():
                    raise ValueError("Bounded upstream trace differs.")
                wit=policy.compare_witness(dec,d,e,b,None)
                if constrained:
                    if not bounded.replay_matches(a,mode,cap,debt):raise ValueError("Independent bounded replay differs.")
                    r=a[4];flags=a[5]
                    constraint={"corrections":int(np.count_nonzero(flags[:,0])),"saturations":int(np.count_nonzero(flags[:,1])),
                      "impossible":int(np.count_nonzero(flags[:,2])),"state_peak":float(np.max(abs(r))),
                      "output_deviation_peak":float(np.max(abs(e-d))),
                      "cap_ok":bool(np.all(abs(e-d)<=cap) and not np.any(flags[:,2]) and np.max(abs(r))<=4*cap),
                      "debt_sha256":direct.trace_hash(r),"flags_sha256":bits.sha256(flags.tobytes()).hexdigest()}
                    negative=bounded.control(a,mode,cap,debt)
                else:
                    bits.require_replay(mode,d,b);negative=bits.corrupted_bits_control(mode,dec,d,b)
                    constraint={"cap_ok":True,"output_deviation_peak":float(np.max(abs(e-d)))}
                if not negative["decimal_refused"] or not negative["replay_refused"]:raise ValueError("Bit corruption not detected.")
                blocks=direct.partition(len(x));part=runner(exe,x,blocks);fresh=runner(exe,x);reset=runner(exe,x,blocks,True)
                state={"partition_equal":bounded.same_capture(a,part),"fresh_equal":bounded.same_capture(a,fresh),
                       "negative_difference":poly.peak(e,reset[2])}
                state["qualified"]=bool(state["partition_equal"] and state["fresh_equal"] and state["negative_difference"]>1e-6)
                m=numeric.numerical(e,js[kind],kind,case,obs,rate,mapping,f,refs);prec=precision[kind]
                def gate(prefix):return bool(numeric.gate(m,prefix) and prec["precision_ok"] and state["qualified"] and constraint["cap_ok"])
                qualified=gate("diagnostic")
                attribution_result=None
                if not qualified:
                    attribution_result,_=peak.layers(e,d,js[kind],b)
                row[kind]={"witnesses":wit,"constraint":constraint,"state":state,"numeric":m,"precision":prec,
                           "reference_hashes":{k:direct.trace_hash(v) for k,v in js[kind].items()},
                           "input_sha256":direct.trace_hash(x),"output_peak":float(np.max(abs(e))),"pre_output_peak":float(np.max(abs(d))),
                           "bit_negative":negative,"qualified":qualified,"original_reference_qualified":gate("original"),
                           "refusal_attribution":attribution_result}
                traces[strategy][kind]={**js[kind],"N":e}
        raw_by[strategy]=raw
        records[strategy]={"identity":identity,"stimuli":row}
    return {"output":obs,"status":"measured","mode":mode,"variants":records},traces


def measure_deck(case,plan,prior):
    rate,mode=plan["selection"];inputs=stimuli();reference=direct.nominal_reference(case)
    if scalar.planner.ref_hashes(reference)!=plan["reference"]:raise ValueError("Frozen nominal reference differs.")
    outputs=[];all_traces={s:{} for s in STRATEGIES}
    for obs in case.outputs:
        try:
            row,t=measure_lane(case,obs,plan,prior,inputs,reference)
            for s in STRATEGIES:all_traces[s][obs]=t[s]
        except (ValueError,RuntimeError,OSError,subprocess.SubprocessError,np.linalg.LinAlgError) as exc:
            row={"output":obs,"status":"blocked","reason":str(exc)}
        outputs.append(row)
    result={}
    for strategy in STRATEGIES:
        if set(all_traces[strategy])!=set(case.outputs):
            result[strategy]={"status":"incomplete"};continue
        t=all_traces[strategy]
        sums={k:sustained.sum_stimulus(t,case.outputs,k,x,rate) for k,x in inputs.items()}
        perturb={k:scalar.perturbed_control(case,t,k,x,rate,mode) for k,x in inputs.items()}
        v=[o["variants"][strategy] for o in outputs]
        result[strategy]={"status":"measured","conservation":sums,"perturbation":perturb,
           "qualified":{k:bool(all(o["stimuli"][k]["qualified"] for o in v) and sums[k]["qualified"] and perturb[k]["negative_refused"]) for k in inputs}}
    return {"network":case.name,"selection":plan["selection"],"outputs":outputs,"strategies":result,
            "status":"measured" if all(o["status"]=="measured" for o in outputs) else "incomplete"}


def run(plan,wider_path):
    rows=[]
    for c,p,r in load_plan(plan,wider_path):
        try:row=measure_deck(c,p,r)
        except (ValueError,RuntimeError,OSError,subprocess.SubprocessError,np.linalg.LinAlgError) as exc:
            row={"network":c.name,"selection":p["selection"],"status":"blocked","reason":str(exc),"outputs":[]}
        rows.append(row)
    summary={}
    for strategy in STRATEGIES:
        obs=[o["variants"][strategy] for n in rows for o in n["outputs"] if o["status"]=="measured"]
        decks=[n["strategies"][strategy] for n in rows if n["status"]=="measured"]
        summary[strategy]={k:{"lane_qualified":sum(o["stimuli"][k]["qualified"] for o in obs),
                              "deck_qualified":sum(n["qualified"][k] for n in decks),
                              "original_reference_qualified":sum(o["stimuli"][k]["original_reference_qualified"] for o in obs),
                              "cap_impossible_samples":sum(o["stimuli"][k]["constraint"].get("impossible",0) for o in obs)}
                           for k in stimuli()}
    return {"scope":"new synthetic f32 amplitude stress; no release/admission","wider_sha256":WIDER_SHA,
            "status":"measured" if all(n["status"]=="measured" for n in rows) else "incomplete",
            "rows":rows,"summary":summary}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--plan",type=Path,required=True);p.add_argument("--wider",type=Path,required=True)
    a=p.parse_args();r=run(a.plan,a.wider);print(json.dumps(r,indent=2,allow_nan=False));raise SystemExit(0 if r["status"]=="measured" else 1)
