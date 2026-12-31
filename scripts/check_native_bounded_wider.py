"""Wider actual scalar replay of the frozen 70 nV carry candidate."""
import argparse
import json
from pathlib import Path
import subprocess

import numpy as np

from scripts import check_native_bounded_output_feedback as bounded
from scripts import check_native_sustained_peak_attribution as peak
from scripts import check_native_second_holdout_shared as sustained
from scripts import check_native_guard_horizon_holdout as scalar
from scripts import check_native_shared_bits_plugin as numeric
from scripts import check_native_holdout_spectral_attribution as attribution
from scripts import check_native_holdout_bits as bits
from scripts import check_native_bits_policy as policy
from scripts import check_native_adaptive_holdout as holdout
from scripts import check_native_quantization_feedback as feedback
from scripts import check_native_polyphase_host as native
from scripts import check_nominal_rate_fidelity as rates
from scripts import check_oversampled_host_fidelity as direct
from scripts import check_polyphase_host_fidelity as poly

BOUNDED_SHA="60e397f48fe80cba5f6c6429b7fa0cfc4083c413d3f93e6e1e4ddc7167d9ba32"
CHOSEN="70n_carry"
STRATEGIES=("unbounded",CHOSEN)


def load_prior(plan,scalar_path,sustained_path,bounded_path):
    p=attribution.exact_report(plan,scalar.PLAN_SHA)
    s=attribution.exact_report(scalar_path,sustained.SCALAR_SHA)
    u=attribution.exact_report(sustained_path,peak.PRIOR_SHA)
    b=attribution.exact_report(bounded_path,BOUNDED_SHA)
    if any(r["status"]!="measured" for r in (p,s,u,b)):
        raise ValueError("Frozen evidence incomplete.")
    winners=[v for v,r in b["summary"].items() if r["complete_pass"]]
    if CHOSEN not in winners or min(bounded.VARIANTS[x][0] for x in winners)!=bounded.VARIANTS[CHOSEN][0]:
        raise ValueError("Frozen smallest complete-pass candidate changed.")
    overlap={(r["network"],r["output"],r["stimulus"]):next(x for x in r["variants"] if x["variant"]==CHOSEN) for r in b["rows"]}
    rows=[]
    for c,plan_row,old,urow in zip(scalar.planner.population(),p["networks"],s["rows"],u["rows"],strict=True):
        if not (c.name==plan_row["network"]==old["network"]==urow["network"]) or not (plan_row["selection"]==old["selection"]==urow["selection"]):
            raise ValueError("Frozen cohort differs.")
        if (plan_row["selection"] is None)!=(old["status"]==urow["status"]=="prediction_refused"):
            raise ValueError("Frozen guard disposition differs.")
        rows.append((c,plan_row,old,urow))
    return rows,overlap


def prior_lane(old,urow,obs,mode,kind):
    scalar_lane=next(o for o in old["outputs"] if o["output"]==obs)
    if kind in sustained.SUSTAINED:
        pr=next(o for o in urow["strategies"]["policy"]["outputs"] if o["output"]==obs)["stimuli"][kind]
        return {"witness":pr["witnesses"],"hashes":pr["reference_sha256"],"numeric":pr["numeric"],
                "precision":pr["precision"],"state":pr["state"],"qualified":pr["qualified"]}
    variant=scalar_lane["variants"][mode];pr=variant["stimuli"][kind]
    r={"witness":pr["witnesses"],"hashes":scalar_lane["reference_hashes"][kind],"numeric":pr["exact"],
               "precision":scalar_lane["precision"][kind],"qualified":pr["diagnostic_qualified"]}
    if kind=="nonimpulse":r["state"]=variant["state"]
    return r


def measure_lane(case,obs,plan,old,urow,inputs,reference,overlap):
    rate,mapping=plan["selection"];factor=rate//48000;mode=policy.choice(obs,"policy");f,refs,_=reference
    src=feedback.shaped_source(case,obs,rate,mapping,"all")
    js={};prior={}
    for kind,x in inputs.items():
        p=prior_lane(old,urow,obs,mode,kind);prior[kind]=p
        js[kind]={}
        for k,source in (("C",src),("J",rates.diagnostic_source(case,obs,rate,mapping)),
                         ("S",holdout.reference_source(case,obs,rate,mapping))):
            js[kind][k],_=native.js_render(source,x,factor)
        if {k:direct.trace_hash(v) for k,v in js[kind].items()}!=p["hashes"]:
            raise ValueError("Frozen scalar C/S/J hashes differ.")
    raw_by={};records={};traces={};identity0=None
    for strategy in STRATEGIES:
        constrained=strategy!="unbounded"
        cap,debt=bounded.VARIANTS[CHOSEN]
        harness=bounded.bounded_harness(mode,factor,cap,debt) if constrained else bits.bit_harness(mode,factor)
        runner=bounded.capture if constrained else bits.capture
        row={};raw={};traces[strategy]={}
        with native.native_executable(src,rate,harness=harness) as (exe,identity):
            if identity0 and any(identity[k]!=identity0[k] for k in ("source_sha256","generated_cpp_sha256","generated_header_sha256","compiler")):
                raise ValueError("Bounded policy changed upstream identity.")
            if not identity0:identity0=identity
            for kind,x in inputs.items():
                p=prior[kind]
                a=runner(exe,x);raw[kind]=a;dec,d,e,b=a[:4]
                if constrained and d.tobytes()!=raw_by["unbounded"][kind][1].tobytes():
                    raise ValueError("Bounded upstream trace differs.")
                wit=policy.compare_witness(dec,d,e,b,None if constrained else p["witness"])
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
                m=numeric.numerical(e,js[kind],kind,case,obs,rate,mapping,f,refs);prec=p["precision"]
                def gate(prefix):
                    return bool(numeric.gate(m,prefix) and prec["precision_ok"] and prec.get("spectral_ok",True) and state["qualified"] and constraint["cap_ok"])
                qualified=gate("diagnostic")
                if not constrained and (m!=p["numeric"] or qualified!=p["qualified"] or ("state" in p and state!=p["state"])):
                    raise ValueError("Frozen unbounded numeric/state result differs.")
                old_overlap=overlap.get((case.name,obs,kind)) if constrained else None
                if old_overlap and (wit!=old_overlap["witnesses"] or m!=old_overlap["numeric"] or constraint!=old_overlap["bounded"] or state!=old_overlap["state"]):
                    raise ValueError("Bounded development witness changed.")
                row[kind]={"witnesses":wit,"constraint":constraint,"state":state,"numeric":m,"precision":prec,
                    "bit_negative":negative,"selected_overlap":old_overlap is not None,"qualified":qualified,"original_reference_qualified":gate("original")}
                traces[strategy][kind]={**js[kind],"N":e}
        prefix={}
        if "extended" in inputs:
            keys=("A","D","E","bits","debt","flags") if constrained else ("A","D","E","bits")
            prefix={k:v.tobytes()==w[:len(v)].tobytes() for k,v,w in zip(keys,raw["impulse"],raw["extended"],strict=True)}
            prefix.update({k:v.tobytes()==js["extended"][k][:len(v)].tobytes() for k,v in js["impulse"].items()})
        selected="extended" if "extended" in inputs else "impulse"
        def pair(k,label):return all(row[t][label] for t in (k,"nonimpulse"))
        records[strategy]={"identity":identity,"stimuli":row,"prefix":prefix,
              "short_qualified":pair("impulse","qualified"),"selected_qualified":pair(selected,"qualified") and all(prefix.values()),
              "short_original_reference_qualified":pair("impulse","original_reference_qualified"),
              "selected_original_reference_qualified":pair(selected,"original_reference_qualified") and all(prefix.values()),
              "extended_qualified":row["extended"]["qualified"] and all(prefix.values()) if prefix else None}
        raw_by[strategy]=raw
    old_policy=next(v for v in old["outputs"] if v["output"]==obs)["variants"][mode]
    if any(records["unbounded"][k]!=old_policy[k] for k in ("short_qualified","selected_qualified","short_original_reference_qualified","selected_original_reference_qualified")):
        raise ValueError("Frozen original/selected unbounded outcome differs.")
    return {"output":obs,"status":"measured","mode":mode,"variants":records},traces


def measure_deck(case,plan,old,urow,overlap):
    if plan["selection"] is None:return {"network":case.name,"status":"prediction_refused","selection":None,"outputs":old["outputs"]}
    rate,mode=plan["selection"];inputs={**scalar.inputs_for(plan),**sustained.new_inputs()}
    reference=direct.nominal_reference(case)
    if scalar.planner.ref_hashes(reference)!=plan["reference"]:raise ValueError("Frozen nominal reference differs.")
    outputs=[];all_traces={s:{} for s in STRATEGIES}
    for obs in case.outputs:
        try:
            row,t=measure_lane(case,obs,plan,old,urow,inputs,reference,overlap)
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
        if strategy=="unbounded":
            if sums!=urow["strategies"]["policy"]["conservation"] or perturb!=urow["strategies"]["policy"]["perturbation"]:
                raise ValueError("Frozen unbounded conservation differs.")
        v=[o["variants"][strategy] for o in outputs]
        selected="extended" if "extended" in inputs else "impulse"
        def agg(keys):return all(sums[k]["qualified"] and perturb[k]["negative_refused"] for k in keys)
        result[strategy]={"status":"measured","conservation":sums,"perturbation":perturb,
              "short_qualified":all(o["short_qualified"] for o in v) and agg(("impulse","nonimpulse")),
              "selected_qualified":all(o["selected_qualified"] for o in v) and agg((selected,"nonimpulse")),
              "sustained_qualified":{k:all(o["stimuli"][k]["qualified"] for o in v) and agg((k,)) for k in sustained.SUSTAINED}}
    return {"network":case.name,"status":"measured" if all(o["status"]=="measured" for o in outputs) else "incomplete",
            "selection":plan["selection"],"horizon":plan["horizon"],"outputs":outputs,"strategies":result}


def run(plan,scalar_path,sustained_path,bounded_path):
    prior,overlap=load_prior(plan,scalar_path,sustained_path,bounded_path);rows=[]
    for case,p,old,u in prior:
        try:r=measure_deck(case,p,old,u,overlap)
        except (ValueError,RuntimeError,OSError,subprocess.SubprocessError,np.linalg.LinAlgError) as exc:
            r={"network":case.name,"status":"blocked","reason":str(exc),"selection":p["selection"],"outputs":[]}
        rows.append(r)
    summary={}
    for strategy in STRATEGIES:
        obs=[o["variants"][strategy] for n in rows for o in n["outputs"] if o["status"]=="measured"]
        decks=[n["strategies"][strategy] for n in rows if n["status"]=="measured"]
        summary[strategy]={"original_short":sum(o["short_qualified"] for o in obs),
            "selected":sum(o["selected_qualified"] for o in obs),"extended":sum(o["extended_qualified"] is True for o in obs),
            "sustained_lane":sum(o["stimuli"][k]["qualified"] for o in obs for k in sustained.SUSTAINED),
            "short_decks":sum(n["short_qualified"] for n in decks),"selected_decks":sum(n["selected_qualified"] for n in decks),
            "sustained_decks":sum(n["sustained_qualified"][k] for n in decks for k in sustained.SUSTAINED)}
    return {"scope":"wider bounded carry fixed diagnostic; no product admission","bounded_sha256":BOUNDED_SHA,
            "status":"measured" if all(n["status"] in ("measured","prediction_refused") for n in rows) else "incomplete","rows":rows,"summary":summary}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for a in ("plan","scalar","sustained","bounded"):p.add_argument("--"+a,type=Path,required=True)
    a=p.parse_args();r=run(a.plan,a.scalar,a.sustained,a.bounded)
    print(json.dumps(r,indent=2,allow_nan=False));raise SystemExit(0 if r["status"]=="measured" else 1)
