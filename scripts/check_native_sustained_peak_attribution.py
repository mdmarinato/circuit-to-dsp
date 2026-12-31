"""Attribute actual sustained peak refusals without changing any scalar gate."""
import argparse
import json
from pathlib import Path
import subprocess

import numpy as np

from scripts import check_native_second_holdout_shared as prior_study
from scripts import check_native_guard_horizon_holdout as scalar
from scripts import check_native_shared_bits_plugin as abi_numeric
from scripts import check_native_holdout_spectral_attribution as attribution
from scripts import check_native_holdout_bits as bits
from scripts import check_native_bits_policy as policy
from scripts import check_native_adaptive_holdout as holdout
from scripts import check_native_quantization_feedback as feedback
from scripts import check_native_polyphase_host as native
from scripts import check_nominal_rate_fidelity as rates
from scripts import check_oversampled_host_fidelity as direct
from scripts import check_polyphase_host_fidelity as poly

PRIOR_SHA="ec72f6e75b22924af7f202ddd8298bb4c49f956ea351d672ed181437937c6b8b"
BUDGET=native.NATIVE_WAVEFORM_V
SPOTS=(
    ("holdout2_rlc_high_narrow:0","C","multitone_0.8",False),
    ("holdout2_rlc_high_narrow:0","L","multitone_0.8",False),
    ("holdout2_rlc_high_narrow:0","R","multitone_0.8",True),
    ("holdout2_rlc_high_narrow:0","C","multitone_0.08",True),
    ("holdout2_rlc_high_narrow:0","L","multitone_0.08",True),
    ("holdout2_rlc_high_moderate:0","C","multitone_0.8",True),
    ("holdout2_rlc_high_moderate:0","L","multitone_0.8",True),
)


def nearest(x):
    x=np.asarray(x,dtype=float)
    if not np.isfinite(x).all():raise ValueError("Nonfinite reference.")
    q=x.astype(np.float32).astype(float)
    if not np.isfinite(q).all():raise ValueError("Binary32 range exceeded.")
    return q


def intersection(c,s):
    """The nearest midpoint code minimizes maximum absolute error to C and S."""
    c=np.asarray(c,dtype=float);s=np.asarray(s,dtype=float)
    if c.shape!=s.shape or not len(c) or not np.isfinite(c).all() or not np.isfinite(s).all():
        raise ValueError("Complete finite intersection inputs required.")
    midpoint=(.5*c+.5*s).astype(np.float32)
    # Include both neighbors so rounding of the binary64 midpoint or a tie
    # cannot hide a feasible code. A farther code cannot beat the midpoint.
    candidates=np.stack((midpoint,np.nextafter(midpoint,np.float32(-np.inf)),
                                  np.nextafter(midpoint,np.float32(np.inf)))).astype(float)
    scores=np.maximum(abs(candidates-c),abs(candidates-s))
    i=np.argmin(scores,axis=0);j=np.arange(len(c))
    chosen=candidates[i,j];errors=scores[i,j]
    valid=errors<=BUDGET
    return chosen,valid,errors


def stats(x):
    x=np.asarray(x,dtype=float)
    return {"max_abs":float(np.max(abs(x))),"samples_over_budget":int(np.count_nonzero(abs(x)>BUDGET))}


def layers(e,d,js,b):
    c=js["C"];s=js["S"];j=js["J"]
    residual={"E_minus_S":e-s,"E_minus_C":e-c,"E_minus_D":e-d,
              "D_minus_S":d-s,"D_minus_C":d-c,"S_minus_C":s-c,"S_minus_J":s-j}
    tess={k:residual["E_minus_"+k]-residual["E_minus_D"]-residual["D_minus_"+k] for k in ("S","C")}
    closure=max(float(np.max(abs(v))) for v in tess.values())
    if closure>1e-15:raise ValueError("Signed time-domain residual closure failed.")
    q={"D":nearest(d),"S":nearest(s),"C":nearest(c)}
    q["midpoint"],feasible,bound=intersection(c,s)
    indices={}
    for label in ("S","C"):
        i=int(np.argmax(abs(residual["E_minus_"+label])))
        indices[label]={"sample":i,"actual_code":f"{int(b[i]):08x}",
          "values":{"E":float(e[i]),"D":float(d[i]),"S":float(s[i]),"C":float(c[i]),"J":float(j[i])},
          "signed":{k:float(v[i]) for k,v in residual.items()},
          "counterfactual":{k:{"value":float(v[i]),"code":f"{int(np.float32(v[i]).view(np.uint32)):08x}"} for k,v in q.items()},
          "closure":float(tess[label][i]),"joint_feasible":bool(feasible[i]),"minimum_joint_error":float(bound[i])}
    return {"peaks":{k:stats(v) for k,v in residual.items()},
            "closure_max":closure,"worst":indices,
            "reference_nearest":{k:stats(q[k]-js[k]) for k in ("S","C")},
            "joint_intersection":{"samples":len(feasible),"feasible":int(np.count_nonzero(feasible)),
                                  "impossible":int(np.count_nonzero(~feasible)),"worst_minimum_error":float(np.max(bound)),
                                  "closest_codes_sha256":bits.bits_hash(q["midpoint"].astype(np.float32).view(np.uint32))}},q


def load_prior(plan,previous):
    p=attribution.exact_report(plan,scalar.PLAN_SHA)
    r=attribution.exact_report(previous,PRIOR_SHA)
    if p["status"]!="measured" or r["status"]!="measured" or r["prior_sha256"]!=prior_study.SCALAR_SHA:
        raise ValueError("Frozen cohort incomplete.")
    plans={v["network"]:v for v in p["networks"]};results={v["network"]:v for v in r["rows"]}
    cases={c.name:c for c in scalar.planner.population()}
    result=[]
    for name,o,kind,passed in SPOTS:
        case=cases[name];plan=plans[name];old=results[name]
        if old["status"]!="measured" or old["selection"]!=plan["selection"]:raise ValueError("Frozen selected rate differs.")
        aliases={}
        for strategy in policy.STRATEGIES:
            v=policy.choice(o,strategy)
            lane=next(x for x in old["strategies"][strategy]["outputs"] if x["output"]==o)
            row=lane["stimuli"][kind]
            if lane["variant"]!=v or row["qualified"]!=passed:raise ValueError("Frozen sustained disposition differs.")
            if v in aliases and aliases[v]!=row:raise ValueError("Shared baseline alias changed.")
            aliases[v]=row
        result.append((case,o,kind,plan["selection"],aliases))
    return result


def measure(case,obs,kind,selection,previous):
    rate,mode=selection;factor=rate//48000;x=prior_study.new_inputs()[kind]
    source=feedback.shaped_source(case,obs,rate,mode,"all")
    js={}
    for k,src in (("J",rates.diagnostic_source(case,obs,rate,mode)),("C",source),
                  ("S",holdout.reference_source(case,obs,rate,mode))):
        js[k],_=native.js_render(src,x,factor)
    ref_hash={k:direct.trace_hash(v) for k,v in js.items()}
    f,refs,ratios=direct.nominal_reference(case)
    if ratios[obs]>1:raise ValueError("Independent nominal reference refused.")
    precision,_=scalar.precision_reference(case,obs,rate,mode,"nonimpulse",x,js,f)
    records=[];first_d=None
    for variant,old in previous.items():
        if ref_hash!=old["reference_sha256"] or precision!=old["precision"]:
            raise ValueError("Frozen C/S/J or independent reference differs.")
        with native.native_executable(source,rate,harness=bits.bit_harness(variant,factor)) as (exe,identity):
            a,d,e,b=bits.capture(exe,x);bits.require_replay(variant,d,b)
            witness=policy.compare_witness(a,d,e,b,old["witnesses"])
            if first_d is not None and not np.array_equal(first_d,d):raise ValueError("Output-only mode changed pre-output sums.")
            if first_d is None:first_d=d
            blocks=direct.partition(len(x));part=bits.capture(exe,x,blocks);fresh=bits.capture(exe,x);negative=bits.capture(exe,x,blocks,True)
            state={"partition_equal":all(np.array_equal(v,w) for v,w in zip((a,d,e,b),part,strict=True)),
                   "fresh_equal":all(np.array_equal(v,w) for v,w in zip((a,d,e,b),fresh,strict=True)),
                   "negative_difference":poly.peak(e,negative[2])}
            state["qualified"]=bool(state["partition_equal"] and state["fresh_equal"] and state["negative_difference"]>1e-6)
            if state!=old["state"]:raise ValueError("Frozen sustained state witness differs.")
        actual=abi_numeric.numerical(e,js,kind,case,obs,rate,mode,f,refs)
        if actual!=old["numeric"] or bool(abi_numeric.gate(actual,"diagnostic") and precision["precision_ok"] and state["qualified"])!=old["qualified"]:
            raise ValueError("Frozen sustained numeric gate differs.")
        attribution_result,q=layers(e,d,js,b)
        variants={"pre_output_binary64":d,**{"nearest_"+k:v for k,v in q.items()}}
        counter={k:{"sha256":direct.trace_hash(v),"numeric":abi_numeric.numerical(v,js,kind,case,obs,rate,mode,f,refs)}
                 for k,v in variants.items()}
        records.append({"variant":variant,"status":"measured","identity":identity,"witnesses":witness,
                    "reference_sha256":ref_hash,"precision":precision,"state":state,"actual":actual,
                    "actual_qualified":old["qualified"],"attribution":attribution_result,"counterfactual":counter,
                    "bit_negative":bits.corrupted_bits_control(variant,a,d,b)})
    return records


def run(plan,prior):
    rows=[]
    for case,o,kind,selection,previous in load_prior(plan,prior):
        row={"network":case.name,"output":o,"stimulus":kind,"selection":selection}
        try:row.update(status="measured",variants=measure(case,o,kind,selection,previous))
        except (ValueError,RuntimeError,OSError,subprocess.SubprocessError,np.linalg.LinAlgError) as exc:
            row.update(status="blocked",reason=str(exc))
        rows.append(row)
    return {"scope":"sustained peak attribution; no counterfactual admitted","prior_sha256":PRIOR_SHA,
            "status":"measured" if all(r["status"]=="measured" for r in rows) else "incomplete","rows":rows}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--plan",type=Path,required=True);p.add_argument("--prior",type=Path,required=True)
    a=p.parse_args();r=run(a.plan,a.prior);print(json.dumps(r,indent=2,allow_nan=False));raise SystemExit(0 if r["status"]=="measured" else 1)
