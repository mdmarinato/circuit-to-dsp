"""Prospective original pole-feasibility and bounded tail diagnostic."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

import numpy as np

from scripts import check_native_adaptive_holdout as holdout
from scripts import check_native_physical_state_precision as physical
from scripts import check_nominal_rate_fidelity as rates
from scripts import check_oversampled_host_fidelity as direct
from scripts import check_polyphase_host_fidelity as poly
from scripts import check_native_polyphase_host as native
from scripts import check_native_quantization_feedback as feedback

PRIOR_SHA="14db790de14acaf48e529c8ff0d331f9242354ee1cee833e9d32fffe41034f8b"
TAIL_DECKS=("holdout_rlc_low_broad:0","holdout_rlc_low_moderate:0")
SAMPLES=32768


def prior_map(path):
    raw=Path(path).read_bytes()
    if sha256(raw).hexdigest()!=PRIOR_SHA:
        raise ValueError("Expected exact checkpoint 133 report.")
    data=json.loads(raw)
    plans={p["network"]:p for p in data["plans"]}
    results={r["network"]:r for r in data["networks"]}
    if (set(plans)!=set(results) or set(plans)!={c.name for c in holdout.population()} or
        sum(len(n["outputs"]) for n in results.values())!=35 or
        sum(len(p["candidates"])*len(p["scalar_minimum"]) for p in plans.values())!=280):
        raise ValueError("Frozen holdout population differs.")
    return plans,results


def feasibility(case,plan):
    rows=[]
    for candidate in plan["candidates"]:
        rate,mode=candidate["rate"],candidate["mode"]
        outputs={}
        for output in case.outputs:
            a,delta,b,c,d=physical.physical_state(case,output,rate,mode)
            pole=float(np.max(abs(np.linalg.eigvals(a))))
            try:
                physical.guard(a,delta,b,c,d,"ordered_two_word")
                guard=True;reason=None
            except ValueError as exc:
                guard=False;reason=str(exc)
            nominal=candidate["outputs"][output]["eligible"]
            outputs[output]={"nominal_eligible":nominal,"physical_guard":guard,"pole_max":pole,
                             "feasible":bool(nominal and guard),"refusal":reason}
        rows.append({"rate":rate,"mode":mode,"outputs":outputs,"common_feasible":all(v["feasible"] for v in outputs.values())})
    common=next(([r["rate"],r["mode"]] for r in rows if r["common_feasible"]),None)
    return {"network":case.name,"original_selection":plan["selection"],"first_feasible":common,"candidates":rows}


def reference_metrics(trace,f,theory):
    error=rates.errors(direct.dtft(trace,f,direct.BASE_RATE),theory)
    tail=float(np.max(abs(trace[-256:])))
    return {"frequency_errors":error,"tail":tail,
            "frequency_ok":bool(rates.within_implementation_limits(error)),
            "tail_ok":tail<=direct.TAIL_LIMIT}


def measure_output(case,output,prior,x,f,theory,rate=384000):
    factor=rate//direct.BASE_RATE
    old=prior["original"]["result"]
    stable=next(r for r in prior["alternative"] if r["stimulus"]=="impulse")
    original=rates.diagnostic_source(case,output,rate,"ordinary")
    candidate=feedback.shaped_source(case,output,rate,"ordinary","all")
    source_s=holdout.reference_source(case,output,rate,"ordinary")
    j,jh=native.js_render(original,x,factor)
    c,ch=native.js_render(candidate,x,factor)
    s,sh=native.js_render(source_s,x,factor)
    with feedback.factory("all")(candidate,rate) as (exe,identity):
        n=native.native_render(exe,x)
    traces={"J":j,"C":c,"S":s,"N":n}
    expected={"J":old["impulse"]["original_js_sha256"],"C":old["impulse"]["js_sha256"],
              "S":stable["S_sha256"],"N":old["impulse"]["native_sha256"]}
    # Raw base-rate prefix, not a shifted or aligned comparison.
    prefix={key:{"actual":direct.trace_hash(v[:direct.IMPULSE_SAMPLES]),"expected":expected[key],
                 "exact":direct.trace_hash(v[:direct.IMPULSE_SAMPLES])==expected[key]} for key,v in traces.items()}
    identity_ok=(identity==old["identity"] and ch==old["js_compiler_sha256"] and sh==stable["S_compiler_sha256"])
    metrics={key:reference_metrics(v,f,theory) for key,v in traces.items()}
    errors={"C_minus_J":poly.peak(c,j),"C_minus_S":poly.peak(c,s),
            "N_minus_J":poly.peak(n,j),"N_minus_C":poly.peak(n,c),"N_minus_S":poly.peak(n,s)}
    def gate(keys):
        return all(metrics[k]["frequency_ok"] and metrics[k]["tail_ok"] for k in keys)
    prefix_ok=bool(identity_ok and all(v["exact"] for v in prefix.values()))
    j_pass=bool(prefix_ok and gate(("J","C","N")) and errors["C_minus_J"]<=physical.JS_REFERENCE_LIMIT and
                max(errors["N_minus_J"],errors["N_minus_C"])<=native.NATIVE_WAVEFORM_V)
    s_pass=bool(prefix_ok and gate(("S","C","N")) and errors["C_minus_S"]<=physical.JS_REFERENCE_LIMIT and
                max(errors["N_minus_S"],errors["N_minus_C"])<=native.NATIVE_WAVEFORM_V)
    return {"output":output,"status":"measured","old_original_qualified":prior["original"]["qualified"],
            "old_alternative_qualified":prior["alternative_qualified"],
            "prefix":prefix,"identity_ok":identity_ok,"original_js_compiler_sha256":jh,"candidate_compiler_sha256":ch,
            "stable_compiler_sha256":sh,"identity":identity,"metrics":metrics,"waveform_errors":errors,
            "raw_hashes":{key:direct.trace_hash(v) for key,v in traces.items()},
            "extended_original_impulse_qualified":j_pass,"extended_alternative_impulse_qualified":s_pass},traces


def conservation(case,rate,traces,x):
    if set(traces)!=set(case.outputs):
        raise ValueError("Incomplete oriented tail traces.")
    wire=poly.decimate(poly.interpolate(x,rate//direct.BASE_RATE),rate//direct.BASE_RATE)
    rows={}
    for label in ("J","C","S","N"):
        bound=len(case.outputs)*(physical.JS_REFERENCE_LIMIT+(native.NATIVE_WAVEFORM_V if label=="N" else 0.))
        total=np.sum([traces[o][label] for o in case.outputs],axis=0)
        omitted=total-traces[case.outputs[-1]][label]
        error=poly.peak(total,wire);negative=poly.peak(omitted,wire)
        rows[label]={"sum_sha256":direct.trace_hash(total),"wire_sha256":direct.trace_hash(wire),
                     "bound":bound,"error":error,"omission_error":negative,
                     "qualified":bool(error<=bound and negative>bound)}
    return {"status":"measured","rows":rows,
            "original_qualified":all(rows[k]["qualified"] for k in ("J","C","N")),
            "alternative_qualified":all(rows[k]["qualified"] for k in ("S","C","N"))}


def measure(case,prior):
    rate,mode=prior["selection"]
    if rate!=384000 or mode!="ordinary":
        raise ValueError("Frozen tail selection differs.")
    x=np.zeros(SAMPLES);x[0]=1.
    f=rates.frequency_grid(case);rows=[];traces={}
    for output in case.outputs:
        old=next(o for o in prior["outputs"] if o["output"]==output)
        try:
            theory=direct.multirate_theory(case,output,f,rate//48000,mode)
            row,v=measure_output(case,output,old,x,f,theory,rate)
            rows.append(row);traces[output]=v
        except (ValueError,RuntimeError,OSError,subprocess.SubprocessError,np.linalg.LinAlgError) as exc:
            rows.append({"output":output,"status":"blocked","reason":str(exc)})
    try:sum_=conservation(case,rate,traces,x)
    except ValueError as exc:sum_={"status":"blocked","reason":str(exc),"original_qualified":False,"alternative_qualified":False}
    return {"network":case.name,"rate":rate,"mode":mode,"status":"measured" if all(r["status"]=="measured" for r in rows) else "incomplete",
            "outputs":rows,"conservation":sum_}


def run(path):
    plans,results=prior_map(path)
    cases={c.name:c for c in holdout.population()}
    audit=[feasibility(c,plans[c.name]) for c in cases.values()]
    decks=[measure(cases[name],results[name]) for name in TAIL_DECKS]
    return {"scope":"original pole-feasibility and longer impulse diagnostic; no product admission",
            "prior_sha256":PRIOR_SHA,"status":"measured" if all(d["status"]=="measured" for d in decks) else "incomplete",
            "audit":audit,"extended_samples":SAMPLES,"original_samples":direct.IMPULSE_SAMPLES,"decks":decks}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--prior",required=True,type=Path);a=p.parse_args()
    report=run(a.prior);print(json.dumps(report,indent=2,allow_nan=False))
    raise SystemExit(0 if report["status"]=="measured" else 1)
