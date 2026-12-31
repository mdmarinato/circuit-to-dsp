"""Prospective common-deck rate selection over the frozen 15/40 cohort."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

import numpy as np

from scripts import check_nominal_rate_fidelity as rates
from scripts import check_oversampled_host_fidelity as direct
from scripts import check_polyphase_host_fidelity as poly
from scripts import check_native_polyphase_host as native
from scripts import check_native_quantization_feedback as feedback
from scripts import check_native_physical_state_precision as physical

PRIOR_SHA="193540c7b5cdf90b812c90d79217a4524419c8d59dbe99b231f0d2dd27c610ec"
PAIRS=tuple((r,m) for r in rates.RATES for m in rates.MODES)


def prior_map(path):
    raw=Path(path).read_bytes()
    if sha256(raw).hexdigest()!=PRIOR_SHA:
        raise ValueError("Expected exact checkpoint 100 rate report.")
    data=json.loads(raw)
    rows={r["name"]:r for r in data["networks"]}
    if (data["status"]!="measured" or set(rows)!={c.name for c in rates.population()} or
        len(rows)!=15 or sum(len(r["outputs"]) for r in rows.values())!=40):
        raise ValueError("Incomplete frozen rate population.")
    return rows


def nominal_pass(metrics):
    return metrics["max_gain_db"]<=rates.BAND_LIMIT[0] and metrics["max_phase_deg"]<=rates.BAND_LIMIT[1]


def select_common(candidates,outputs):
    """Lowest rate, then ordinary, with every oriented output present and passing."""
    if [(r["rate"],r["mode"]) for r in candidates]!=list(PAIRS):
        raise ValueError("Missing or reordered rate/mapping candidates.")
    if any(set(r["outputs"])!=set(outputs) for r in candidates):
        raise ValueError("Incomplete oriented output population.")
    minimum={o:next(([r["rate"],r["mode"]] for r in candidates if r["outputs"][o]["eligible"]),None) for o in outputs}
    common=next(([r["rate"],r["mode"]] for r in candidates if all(r["outputs"][o]["eligible"] for o in outputs)),None)
    return common,minimum


def plan(case,prior):
    # The full original internal-mapping result must replay exactly, before a
    # separate causal host model is evaluated.
    reproduced=rates.evaluate_network(case)
    if reproduced!=prior:
        raise ValueError("Original checkpoint 100 network did not replay exactly.")
    f,refs,ratios=direct.nominal_reference(case)
    if any(r>1 for r in ratios.values()):
        raise ValueError("Independent nominal ngspice reference refused.")
    if f.tolist()!=prior["frequency_hz"]:
        raise ValueError("Original frequency grid differs.")
    candidates=[]
    for rate,mode in PAIRS:
        factor=rate//direct.BASE_RATE
        observed={}
        for output in case.outputs:
            mapped=next(x for x in prior["outputs"][output]["mappings"][mode] if x["rate"]==rate)
            theory=direct.multirate_theory(case,output,f,factor,mode)
            aligned=theory*direct.alignment(f,factor)
            metrics=rates.nominal_metrics(f,aligned,refs[output])
            observed[output]={"metrics":metrics,"eligible":bool(mapped["status"]=="measured" and nominal_pass(metrics)),
                              "pole_max":mapped["pole_max"],"taps_sha256":direct.trace_hash(direct.taps(factor))}
        candidates.append({"rate":rate,"mode":mode,"outputs":observed,
                           "all_eligible":all(r["eligible"] for r in observed.values())})
    common,scalar=select_common(candidates,case.outputs)
    choice={"network":case.name,"family":case.family,"draw":case.draw,"values":prior["values"],
            "tolerance_bps":prior["tolerance_bps"],"input_sha256":prior["input_sha256"],
            "baseline_exact":True,"reference_ratios":ratios,"candidates":candidates,
            "selection":common,"scalar_minimum":scalar,
            "extra_rate_factor_sum":None if common is None or any(v is None for v in scalar.values())
                     else sum((common[0]-v[0])//direct.BASE_RATE for v in scalar.values())}
    return choice,(f,refs,ratios)


def conservation(traces,inputs,factor,outputs):
    if set(traces)!=set(outputs):
        raise ValueError("Incomplete oriented trace set.")
    count=len(outputs)
    js_bound=count*physical.JS_REFERENCE_LIMIT
    native_bound=count*(native.NATIVE_WAVEFORM_V+physical.JS_REFERENCE_LIMIT)
    result={}
    for stimulus,x in inputs.items():
        wire=poly.decimate(poly.interpolate(x,factor),factor)
        js=np.sum([traces[o][stimulus]["original"] for o in outputs],axis=0)
        measured=np.sum([traces[o][stimulus]["native"] for o in outputs],axis=0)
        omitted=measured-traces[outputs[-1]][stimulus]["native"]
        js_error=poly.peak(js,wire);actual_error=poly.peak(measured,wire)
        negative=poly.peak(omitted,wire)
        result[stimulus]={"wire_sha256":direct.trace_hash(wire),"js_sum_sha256":direct.trace_hash(js),
                         "native_sum_sha256":direct.trace_hash(measured),"js_error":js_error,"native_error":actual_error,
                         "omitted_output_error":negative,"js_ok":js_error<=js_bound,"native_ok":actual_error<=native_bound,
                         "negative_refused":negative>native_bound}
    return {"status":"measured","js_bound":js_bound,"native_bound":native_bound,"stimuli":result,
            "qualified":all(r["js_ok"] and r["native_ok"] for r in result.values()) and
                        any(r["negative_refused"] for r in result.values())}


def measure_output(case,out,rate,mode,f,reference,ratio,inputs):
    factor=rate//direct.BASE_RATE
    source=rates.diagnostic_source(case,out,rate,mode)
    js_i,ih=native.js_render(source,inputs["impulse"],factor)
    js_n,nh=native.js_render(source,inputs["nonimpulse"],factor)
    if ih!=nh:
        raise ValueError("Original JS compiler identity changed.")
    result=feedback.evaluate(case,out,rate,mode,"all",f,reference,ratio,(js_i,js_n,ih))
    shaped=feedback.shaped_source(case,out,rate,mode,"all")
    traces={}
    # Recreate the actual native executable for independent raw hash replay,
    # then partition it without changing the selected rate.
    with feedback.factory("all")(shaped,rate) as (exe,identity):
        if identity!=result["identity"]:
            raise ValueError("Native replay identity changed.")
        for name,js in (("impulse",js_i),("nonimpulse",js_n)):
            x=inputs[name]
            y=native.native_render(exe,x)
            if direct.trace_hash(y)!=result[name]["native_sha256"] or direct.trace_hash(js)!=result[name]["original_js_sha256"]:
                raise ValueError("Raw native or original JS trace changed.")
            traces[name]={"native":y,"original":js}
        x=inputs["nonimpulse"];y=traces["nonimpulse"]["native"];blocks=direct.partition(len(x))
        blocked=native.native_render(exe,x,blocks)
        fresh=native.native_render(exe,x)
        negative=native.native_render(exe,x,blocks,reset=True)
    state={"whole_sha256":direct.trace_hash(y),"blocked_sha256":direct.trace_hash(blocked),
           "partition_equal":bool(np.array_equal(y,blocked)),"fresh_equal":bool(np.array_equal(y,fresh)),
           "negative_difference":poly.peak(y,negative),"block_count":len(blocks)}
    state["qualified"]=bool(state["partition_equal"] and state["fresh_equal"] and state["negative_difference"]>1e-6)
    qualified=bool(result["qualification"]=="qualified" and result["meets_nominal_target"] and state["qualified"])
    return {"output":out,"status":"measured","result":result,"state":state,"qualified":qualified},traces


def measure(case,choice,ref):
    if choice.get("selection") is None:
        return {"network":case.name,"status":"blocked","selection":None,"reason":choice.get("reason","No common nominal pair."),
                "outputs":[{"output":o,"status":"blocked","qualified":False} for o in case.outputs],"qualified":False}
    rate,mode=choice["selection"];f,refs,ratios=ref
    impulse=np.zeros(direct.IMPULSE_SAMPLES);impulse[0]=1.
    inputs={"impulse":impulse,"nonimpulse":direct.series_nonimpulse_stimulus()}
    traces={};rows=[]
    for output in case.outputs:
        try:
            row,trace=measure_output(case,output,rate,mode,f,refs[output],ratios[output],inputs)
            rows.append(row);traces[output]=trace
        except (ValueError,RuntimeError,OSError,subprocess.SubprocessError,np.linalg.LinAlgError) as exc:
            rows.append({"output":output,"status":"blocked","reason":str(exc),"qualified":False})
    try:
        summed=conservation(traces,inputs,rate//direct.BASE_RATE,case.outputs)
    except (ValueError,RuntimeError,OSError,subprocess.SubprocessError) as exc:
        summed={"status":"blocked","reason":str(exc),"qualified":False}
    return {"network":case.name,"status":"measured" if all(o["status"]=="measured" for o in rows) and summed["status"]=="measured" else "incomplete",
            "selection":choice["selection"],"outputs":rows,"conservation":summed,
            "qualified":bool(all(o["qualified"] for o in rows) and summed["qualified"])}


def run(prior_file,plan_out=None):
    prior=prior_map(prior_file);cases=rates.population();plans=[];refs={}
    # Complete the prospective selection of every deck before any actual Vult
    # compilation or native measurement.
    for case in cases:
        try:
            choice,ref=plan(case,prior[case.name]);plans.append(choice);refs[case.name]=ref
        except (ValueError,RuntimeError,OSError,subprocess.SubprocessError,np.linalg.LinAlgError) as exc:
            plans.append({"network":case.name,"selection":None,"reason":str(exc),"baseline_exact":False})
    plan_raw=json.dumps(plans,indent=2,allow_nan=False)+"\n"
    if plan_out is not None:Path(plan_out).write_text(plan_raw)
    results=[measure(case,choice,refs.get(case.name)) for case,choice in zip(cases,plans,strict=True)]
    return {"scope":"prospective shared nominal-rate native diagnostic only","prior_sha256":PRIOR_SHA,
            "systematic_plan_sha256":sha256(plan_raw.encode()).hexdigest(),"plans":plans,
            "status":"measured" if all(r["status"]=="measured" for r in results) else "incomplete",
            "qualification":"qualified" if all(r["qualified"] for r in results) else "refused","networks":results}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--prior",required=True,type=Path)
    p.add_argument("--plan-out",type=Path);a=p.parse_args()
    report=run(a.prior,a.plan_out)
    print(json.dumps(report,indent=2,allow_nan=False))
    raise SystemExit(0 if report["status"]=="measured" else 1)


if __name__=="__main__":
    main()
