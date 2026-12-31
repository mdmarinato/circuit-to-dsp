"""Wider frozen exact-bit baseline and observation-dependent output diagnostics."""
import argparse
import json
from pathlib import Path
import subprocess

import numpy as np

from scripts import check_native_holdout_bits as bits
from scripts import check_native_holdout_output_feedback as output
from scripts import check_native_holdout_spectral_attribution as attribution
from scripts import check_native_adaptive_holdout as holdout
from scripts import check_native_independent_reference as independent
from scripts import check_native_polyphase_host as native
from scripts import check_native_quantization_feedback as feedback
from scripts import check_native_physical_state_precision as physical
from scripts import check_nominal_rate_fidelity as rates
from scripts import check_oversampled_host_fidelity as direct
from scripts import check_polyphase_host_fidelity as poly

DEVELOPMENT_SHA="50e26b1964a2b3943df30fafeaa973d88cb18c706e17dca267bf0d1579eb7170"
REFERENCE_SHA="1eb31f333c391729e1990c1e6c5d64507be39955e8fab4ff58c68dd60823e7f0"
BITS_SHA="75c730af824ebc8ad36cd0ecd0df9080764bf3789ea95dcb817a9c0e01b2fb63"
GUARDED={"holdout_rc_slow_tail:0","holdout_rlc_low_narrow:0"}
EXTENDED={"holdout_rlc_low_broad:0","holdout_rlc_low_moderate:0"}
STRATEGIES=("baseline","policy")


def choice(obs,strategy):
    if obs not in ("C","R","L") or strategy not in STRATEGIES:
        raise ValueError("Unknown frozen observation or strategy.")
    return "nyq1" if strategy=="policy" and obs=="C" else "baseline"


def load_prior(development,reference,old,tail,bit_path):
    d=attribution.exact_report(development,DEVELOPMENT_SHA)
    s=attribution.exact_report(reference,REFERENCE_SHA)
    h=attribution.exact_report(old,attribution.OLD_SHA)
    t=attribution.exact_report(tail,attribution.TAIL_SHA)
    b=attribution.exact_report(bit_path,BITS_SHA)
    expected=[(d,rates.population(),40),(s,rates.population(),40),(h,holdout.population(),35)]
    for report,cases,count in expected:
        rows=report["networks"]
        if len(rows)!=len(cases) or [n["network"] for n in rows]!=[c.name for c in cases] or sum(len(n["outputs"]) for n in rows)!=count:
            raise ValueError("Frozen cohort differs.")
        if any([o["output"] for o in n["outputs"]]!=list(c.outputs) for n,c in zip(rows,cases,strict=True)):
            raise ValueError("Frozen output identities differ.")
    if {n["network"] for n in h["networks"] if any(o["status"]!="measured" for o in n["outputs"])}!=GUARDED:
        raise ValueError("Frozen pole-blocked cohort differs.")
    for n in h["networks"]:
        if n["network"] in GUARDED and any(o["status"]!="blocked" or o["reason"]!="Physical state pole exceeds original margin." for o in n["outputs"]):
            raise ValueError("Frozen physical refusal differs.")
    ext={n["network"]:n for n in t["decks"]}
    if set(ext)!=EXTENDED or sum(len(n["outputs"]) for n in ext.values())!=6 or t["extended_samples"]!=32768:
        raise ValueError("Frozen extended cohort differs.")
    if b["status"]!="measured" or len(b["rows"])!=7:
        raise ValueError("Frozen bit cohort differs.")
    overlap={}
    for row,(name,obs,kind,passed) in zip(b["rows"],attribution.SPOTS,strict=True):
        if (row["network"],row["output"],row["prior_frequency_gate"])!=(name,obs,passed):
            raise ValueError("Frozen bit observation differs.")
        for v in row["variants"]:
            if v["status"]!="measured":raise ValueError("Incomplete prior bit measurement.")
            overlap[name,obs,v["variant"]]=(kind,v)
    return d["networks"],s["networks"],h["networks"],ext,overlap


def compare_witness(a,d,e,b,expected):
    actual={"decimal_sha256":direct.trace_hash(a),"pre_output_sha256":direct.trace_hash(d),
            "exact_sha256":direct.trace_hash(e),"bits_le_sha256":bits.bits_hash(b)}
    if expected is not None and any(actual[k]!=expected[k] for k in actual):
        raise ValueError("Frozen bit/decimal/pre-output witness changed.")
    return actual


def reference_evidence(row,impulse):
    return bool(row["decimal_repeat"]<=1e-13 and row["S_minus_D"]<=physical.JS_REFERENCE_LIMIT
                and (not impulse or row["spectral_ok"]))


def measure_output(case,obs,rate,mode,old,stable,extended,overlap,development,ref):
    factor=rate//48000
    f,refs,ratios=ref
    if ratios[obs]>1:raise ValueError("Nominal reference refused.")
    prior=old["result"];ident=prior["identity"]
    x=np.zeros(direct.IMPULSE_SAMPLES);x[0]=1.
    inputs={"impulse":x,"nonimpulse":direct.series_nonimpulse_stimulus()}
    if extended is not None:
        xx=np.zeros(32768);xx[0]=1.;inputs["extended"]=xx
    candidate=feedback.shaped_source(case,obs,rate,mode,"all")
    stable_source=independent.reference_source(case,obs,rate) if development else holdout.reference_source(case,obs,rate,mode)
    sources={"C":candidate,"J":rates.diagnostic_source(case,obs,rate,mode),"S":stable_source}
    fs={r["stimulus"]:r for r in stable}
    js={}
    for kind,x in inputs.items():
        js[kind]={}
        k="impulse" if kind=="extended" else kind
        hashes={"C":prior[k]["js_sha256"],"J":prior[k]["original_js_sha256"],"S":fs[k]["S_sha256"]}
        for label,src in sources.items():
            trace,compiler=native.js_render(src,x,factor)
            if kind=="extended":
                if direct.trace_hash(trace)!=extended["raw_hashes"][label] or direct.trace_hash(trace[:direct.IMPULSE_SAMPLES])!=hashes[label]:
                    raise ValueError("Frozen extended reference or prefix changed.")
            elif direct.trace_hash(trace)!=hashes[label]:
                raise ValueError("Frozen compiled JS trace changed.")
            if label=="C" and compiler!=prior["js_compiler_sha256"] or label=="S" and compiler!=fs[k]["S_compiler_sha256"]:
                raise ValueError("Frozen JS compiler identity changed.")
            js[kind][label]=trace
    reports={};captures={}
    variants=tuple(dict.fromkeys(choice(obs,s) for s in STRATEGIES))
    prior_info={"rate":rate,"mode":mode}
    for variant in variants:
        result={};raw={}
        with native.native_executable(candidate,rate,harness=bits.bit_harness(variant,factor)) as (exe,identity):
            if any(identity[k]!=ident[k] for k in ("source_sha256","generated_cpp_sha256","generated_header_sha256","compiler")):
                raise ValueError("Frozen native source or compiler changed.")
            for kind,x in inputs.items():
                a,d,e,b=bits.capture(exe,x);raw[kind]=(a,d,e,b)
                if variant=="baseline":
                    expected=extended["raw_hashes"]["N"] if kind=="extended" else prior[kind]["native_sha256"]
                    if direct.trace_hash(a)!=expected:raise ValueError("Historical decimal trace changed.")
                    if kind=="extended" and direct.trace_hash(a[:direct.IMPULSE_SAMPLES])!=prior["impulse"]["native_sha256"]:
                        raise ValueError("Historical decimal extended prefix changed.")
                elif not np.array_equal(d,captures["baseline"][kind][1]):
                    raise ValueError("Alternative output filter altered upstream sums.")
                if kind=="extended" and not np.array_equal(b[:direct.IMPULSE_SAMPLES],raw["impulse"][3]):
                    raise ValueError("Extended scalar bit prefix changed.")
                bits.require_replay(variant,d,b)
                witness=None;previous=overlap.get((case.name,obs,variant))
                if previous:
                    prior_kind,pr=previous
                    if kind=="nonimpulse":witness=pr["stimuli"]["nonimpulse"]
                    elif (kind=="extended" and prior_kind=="tail") or (kind=="impulse" and prior_kind=="old"):
                        witness=pr["stimuli"]["impulse"]
                witnesses=compare_witness(a,d,e,b,witness)
                metric_kind="nonimpulse" if kind=="nonimpulse" else "impulse"
                actual=output.candidate_metrics(e,js[kind],metric_kind,case,obs,prior_info,refs,f)
                historical=output.candidate_metrics(a,js[kind],metric_kind,case,obs,prior_info,refs,f)
                precision=reference_evidence(fs["impulse" if kind=="extended" else kind],kind=="impulse")
                result[kind]={"witnesses":witnesses,"prior_bits_exact":witness is not None,
                   "negative":bits.corrupted_bits_control(variant,a,d,b),
                   "exact":actual,"decimal":historical,"frozen_precision_ok":precision}
            x=inputs["nonimpulse"];whole=raw["nonimpulse"];blocks=direct.partition(len(x))
            part=bits.capture(exe,x,blocks);fresh=bits.capture(exe,x);negative=bits.capture(exe,x,blocks,True)
            state={"partition_equal":all(np.array_equal(v,w) for v,w in zip(whole,part,strict=True)),
                   "fresh_equal":all(np.array_equal(v,w) for v,w in zip(whole,fresh,strict=True)),
                   "decimal_negative_difference":poly.peak(whole[0],negative[0]),
                   "exact_negative_difference":poly.peak(whole[2],negative[2])}
            state["qualified"]=bool(state["partition_equal"] and state["fresh_equal"] and state["exact_negative_difference"]>1e-6)
            if variant=="baseline" and (state["partition_equal"]!=old["state"]["partition_equal"] or state["fresh_equal"]!=old["state"]["fresh_equal"] or state["decimal_negative_difference"]!=old["state"]["negative_difference"]):
                raise ValueError("Historical state witnesses changed.")
        def full_gate(prefix):
            return bool(state["qualified"] and all(result[k]["exact"][prefix+"_waveform_ok"] and result[k]["frozen_precision_ok"] for k in ("impulse","nonimpulse"))
                        and result["impulse"]["exact"][prefix+"_frequency_ok"] and result["impulse"]["exact"]["nominal_ok"])
        def extended_gate(prefix):
            if extended is None:return None
            r=result["extended"]
            return bool(r["exact"][prefix+"_waveform_ok"] and r["frozen_precision_ok"] and r["exact"][prefix+"_frequency_ok"] and r["exact"]["nominal_ok"])
        reports[variant]={"stimuli":result,"state":state,"identity":identity,
                          "qualified":full_gate("diagnostic"),"original_reference_qualified":full_gate("original"),
                          "extended_qualified":extended_gate("diagnostic"),
                          "extended_original_reference_qualified":extended_gate("original")}
        captures[variant]=raw
    traces={s:{k:{**js[k],"N":captures[choice(obs,s)][k][2]} for k in inputs} for s in STRATEGIES}
    return {"output":obs,"status":"measured","historical_original":old["qualified"],
            "variants":reports,"strategy_modes":{s:choice(obs,s) for s in STRATEGIES}},traces


def sum_witness(traces,obs,kind,rate):
    n=len(obs);length=len(traces[obs[0]][kind]["N"])
    if kind in ("impulse","extended"):
        x=np.zeros(length);x[0]=1.
    else:x=direct.series_nonimpulse_stimulus()
    wire=poly.decimate(poly.interpolate(x,rate//48000),rate//48000)
    rows={}
    for label in ("J","C","S","N"):
        bound=n*(physical.JS_REFERENCE_LIMIT+(native.NATIVE_WAVEFORM_V if label=="N" else 0.))
        total=np.sum([traces[o][kind][label] for o in obs],axis=0)
        omitted=total-traces[obs[-1]][kind][label]
        error=poly.peak(total,wire);negative=poly.peak(omitted,wire)
        rows[label]={"error":error,"omission_error":negative,"bound":bound,"sum_sha256":direct.trace_hash(total),
                     "qualified":bool(error<=bound and negative>bound)}
    return {"rows":rows,"qualified":all(rows[k]["qualified"] for k in ("C","S","N")),
            "original_reference_qualified":all(rows[k]["qualified"] for k in ("J","C","N"))}


def measure_deck(case,old,reference,extended,overlap,development):
    row={"network":case.name,"population":"development" if development else "holdout","selection":old["selection"],
         "historical_original":old["qualified"] if development else old["original_qualified"],
         "historical_alternative":reference["alternative_qualified"] if development else old["alternative_qualified"]}
    if case.name in GUARDED:
        return {**row,"status":"guarded","outputs":[{"output":o["output"],"status":"guarded","reason":o["reason"]} for o in old["outputs"]]}
    rate,mode=old["selection"];ref=direct.nominal_reference(case)
    outputs=[];traces={s:{} for s in STRATEGIES}
    for old_output in old["outputs"]:
        o=old_output["output"]
        old_row=old_output if development else old_output["original"]
        alt=next(v for v in reference["outputs"] if v["output"]==o) if development else old_output
        stable=alt["stimuli"] if development else alt["alternative"]
        ext=next(v for v in extended["outputs"] if v["output"]==o) if extended else None
        try:
            r,t=measure_output(case,o,rate,mode,old_row,stable,ext,overlap,development,ref)
            r["historical_alternative"]=alt["alternative_qualified"]
            if ext:r["historical_extended"]=ext["extended_alternative_impulse_qualified"]
            for s in STRATEGIES:traces[s][o]=t[s]
        except (ValueError,RuntimeError,OSError,subprocess.SubprocessError,np.linalg.LinAlgError) as exc:
            r={"output":o,"status":"blocked","reason":str(exc)}
        outputs.append(r)
    strategies={}
    for s in STRATEGIES:
        if set(traces[s])!=set(case.outputs):
            strategies[s]={"qualified":False,"extended_qualified":False if extended else None,"status":"incomplete"}
            continue
        sums={k:sum_witness(traces[s],case.outputs,k,rate) for k in ("impulse","nonimpulse")}
        if extended:sums["extended"]=sum_witness(traces[s],case.outputs,"extended",rate)
        variants=[o["variants"][choice(o["output"],s)] for o in outputs]
        strategies[s]={"status":"measured","conservation":sums,
           "qualified":all(v["qualified"] for v in variants) and all(sums[k]["qualified"] for k in ("impulse","nonimpulse")),
           "original_reference_qualified":all(v["original_reference_qualified"] for v in variants) and all(sums[k]["original_reference_qualified"] for k in ("impulse","nonimpulse")),
           "extended_qualified":all(v["extended_qualified"] for v in variants) and sums["extended"]["qualified"] if extended else None}
    return {**row,"status":"measured" if all(o["status"]=="measured" for o in outputs) else "incomplete",
            "outputs":outputs,"strategies":strategies}


def summarize(rows):
    result={}
    for population in ("development","holdout"):
        nets=[n for n in rows if n["population"]==population];obs=[o for n in nets for o in n["outputs"]]
        report={"decks":len(nets),"observations":len(obs),"measured":sum(o["status"]=="measured" for o in obs),
                "guarded":sum(o["status"]=="guarded" for o in obs)}
        for s in STRATEGIES:
            measured=[o["variants"][choice(o["output"],s)] for o in obs if o["status"]=="measured"]
            report[s]={"observations_qualified":sum(v["qualified"] for v in measured),
                       "decks_qualified":sum(n.get("strategies",{}).get(s,{}).get("qualified",False) for n in nets),
                       "extended_qualified":sum(v["extended_qualified"] is True for v in measured),
                       "extended_decks_qualified":sum(n.get("strategies",{}).get(s,{}).get("extended_qualified") is True for n in nets)}
        result[population]=report
    return result


def run(development,reference,old,tail,bit_path):
    d,s,h,ext,overlap=load_prior(development,reference,old,tail,bit_path)
    rows=[]
    for case,n,r in zip(rates.population(),d,s,strict=True):
        rows.append(measure_deck(case,n,r,None,overlap,True))
    for case,n in zip(holdout.population(),h,strict=True):
        rows.append(measure_deck(case,n,None,ext.get(case.name),overlap,False))
    return {"scope":"wider frozen exact-bit diagnostic, no historical or product promotion",
            "prior_sha256":[DEVELOPMENT_SHA,REFERENCE_SHA,attribution.OLD_SHA,attribution.TAIL_SHA,BITS_SHA],
            "status":"measured" if all(r["status"] in ("measured","guarded") for r in rows) else "incomplete",
            "rows":rows,"summary":summarize(rows)}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ("development","reference","old","tail","bits"):p.add_argument("--"+arg,required=True,type=Path)
    a=p.parse_args();r=run(a.development,a.reference,a.old,a.tail,a.bits)
    print(json.dumps(r,indent=2,allow_nan=False))
    raise SystemExit(0 if r["status"]=="measured" else 1)
