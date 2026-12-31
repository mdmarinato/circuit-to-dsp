"""Prospective out-of-sample common-rate diagnostics with fixed refusals."""
import argparse
from dataclasses import replace
from decimal import Decimal, localcontext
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
from scripts import check_native_adaptive_rate as adaptive


VALUES=(
    ("rc_low",100000.,None,68e-9),
    ("rc_middle",8200.,None,10e-9),
    ("rc_high",1000.,None,8.2e-9),
    ("rc_slow_tail",100000.,None,1e-6),
    ("rlc_low_broad",220.,.253,10e-6),
    ("rlc_low_moderate",56.,.253,10e-6),
    ("rlc_low_narrow",13.,.253,10e-6),
    ("rlc_middle_broad",1100.,.0633,100e-9),
    ("rlc_middle_moderate",270.,.0633,100e-9),
    ("rlc_middle_narrow",68.,.0633,100e-9),
    ("rlc_high_broad",1500.,.0099,10e-9),
    ("rlc_high_moderate",330.,.0099,10e-9),
    ("rlc_high_narrow",82.,.0099,10e-9),
)


def population():
    return [rates.Network("holdout_"+name,0,r,l,c,(0,None if l is None else 0,0)) for name,r,l,c in VALUES]


def reference_source(case,output,rate,mode,*,perturbed=False):
    if output not in case.outputs or (rate,mode) not in adaptive.PAIRS:
        raise ValueError("Frozen ordinary/prewarp selection required.")
    k=rates.mapping_k(case,rate,mode)
    if perturbed:
        case=replace(case,resistance=case.resistance*1.01)
    literal=lambda x:f"({x:.16e})"
    r=case.resistance;c=case.capacitance
    s=[f"// Independent holdout implicit reference {case.name} {output} {rate} {mode}.",
       "fun filter_sample(x:real, setting:real) : real {","  mem voltage;","  mem previous_input;",
       "  val u = x + previous_input;"]
    if case.inductance is None:
        h=1./(k*r*c)
        s.append(f"  val next_v = ({literal(1.-h)} * voltage + {literal(h)} * u) / {literal(1.+h)};")
        observed="next_v" if output=="C" else "x - next_v"
    else:
        kl=k*case.inductance;inv_kc=1./(k*c)
        s.extend(["  mem current;",f"  val sum_i = (u - 2.0 * voltage + {literal(2.*kl)} * current) / {literal(kl+r+inv_kc)};",
                  "  val next_i = sum_i - current;",f"  val next_v = voltage + {literal(inv_kc)} * sum_i;",
                  f"  val resistive = {literal(r)} * next_i;","  current = next_i;"])
        observed={"C":"next_v","R":"resistive","L":"x - next_v - resistive"}[output]
    s.extend(("  voltage = next_v;","  previous_input = x;",f"  return {observed};","}",
              "fun process(x:real) : real { return filter_sample(x, 1.0); }",
              "fun noteOn(note:int, velocity:int, channel:int) {}","fun noteOff(note:int, channel:int) {}",
              "fun controlChange(control:int, value:int, channel:int) {}"))
    return "\n".join(s)+"\n"


def decimal_trace(high,case,output,rate,mode,precision):
    with localcontext() as ctx:
        ctx.prec=precision
        k=Decimal(2*rate) if mode=="ordinary" else Decimal.from_float(rates.mapping_k(case,rate,mode))
        r=Decimal.from_float(case.resistance);c=Decimal.from_float(case.capacitance)
        p=r*c*k
        if case.inductance is None:
            a=[1+p,1-p];b={"C":[Decimal(1),Decimal(1)],"R":[p,-p]}[output]
        else:
            q=Decimal.from_float(case.inductance)*c*k*k
            a=[1+p+q,2-2*q,1-p+q];b={"C":[Decimal(1),Decimal(2),Decimal(1)],"R":[p,Decimal(0),-p],"L":[q,-2*q,q]}[output]
        b=[v/a[0] for v in b];a=[v/a[0] for v in a]
        x1=x2=y1=y2=Decimal(0);result=np.empty(len(high),dtype=float)
        for i,value in enumerate(high):
            x=Decimal.from_float(float(value))
            y=b[0]*x+b[1]*x1-a[1]*y1
            if len(a)==3:y+=b[2]*x2-a[2]*y2
            result[i]=float(y);y2,y1=y1,y;x2,x1=x1,x
    if not np.isfinite(result).all():raise ValueError("Nonfinite Decimal reference.")
    return result


def extended_decimate(high,factor):
    if np.finfo(np.longdouble).eps>=np.finfo(float).eps or factor not in (1,2,4,8) or len(high)%factor:
        raise ValueError("Extended precision and complete frames required.")
    if factor==1:return np.asarray(high,dtype=np.longdouble)
    return np.convolve(np.asarray(high,dtype=np.longdouble),np.asarray(direct.taps(factor),dtype=np.longdouble),
                       mode="full")[:len(high):factor]


def selected_output(case,out,rate,mode,f,ref,ratio,inputs):
    old,traces=adaptive.measure_output(case,out,rate,mode,f,ref,ratio,inputs)
    fact=rate//48000
    source=reference_source(case,out,rate,mode)
    candidate=feedback.shaped_source(case,out,rate,mode,"all")
    result=old["result"];rows=[];s_traces={}
    for label,x in inputs.items():
        s,sh=native.js_render(source,x,fact);c,ch=native.js_render(candidate,x,fact)
        if direct.trace_hash(c)!=result[label]["js_sha256"] or ch!=result["js_compiler_sha256"]:
            raise ValueError("Candidate trace identity changed.")
        high=poly.interpolate(x,fact)
        d70=decimal_trace(high,case,out,rate,mode,70);d90=decimal_trace(high,case,out,rate,mode,90)
        d=extended_decimate(d70,fact);dr=extended_decimate(d90,fact)
        convergence=max(float(np.max(abs(d70-d90))),float(np.max(abs(d-dr))))
        s_d=float(np.max(abs(np.asarray(s,dtype=np.longdouble)-d)))
        c_s=poly.peak(c,s);n_s=poly.peak(traces[label]["native"],s)
        row={"stimulus":label,"S_sha256":direct.trace_hash(s),"S_compiler_sha256":sh,"D_sha256":direct.trace_hash(d),
             "decimal_repeat":convergence,"S_minus_D":s_d,"C_minus_S":c_s,"native_minus_S":n_s,
             "qualified":bool(convergence<=1e-13 and s_d<=physical.JS_REFERENCE_LIMIT and c_s<=physical.JS_REFERENCE_LIMIT and n_s<=native.NATIVE_WAVEFORM_V)}
        if label=="impulse":
            theory=direct.multirate_theory(case,out,f,fact,mode)
            row["S_frequency_errors"]=rates.errors(direct.dtft(s,f,48000),theory)
            row["D_frequency_errors"]=rates.errors(direct.dtft(np.asarray(d,dtype=float),f,48000),theory)
            row["S_tail"]=float(np.max(abs(s[-256:])));row["D_tail"]=float(np.max(abs(d[-256:])))
            row["spectral_ok"]=bool(rates.within_implementation_limits(row["S_frequency_errors"]) and
                                    rates.within_implementation_limits(row["D_frequency_errors"]) and
                                    max(row["S_tail"],row["D_tail"])<=direct.TAIL_LIMIT)
            row["qualified"] &= row["spectral_ok"]
        rows.append(row);s_traces[label]=s
    other=bool(result["native_frequency_ok"] and result["native_waveform_ok"] and
               rates.within_implementation_limits(result["js_frequency_errors"]) and result["js_tail"]<=direct.TAIL_LIMIT and
               result["meets_nominal_target"] and old["state"]["qualified"])
    return {"output":out,"status":"measured","original":old,"alternative":rows,
            "alternative_qualified":bool(other and all(r["qualified"] for r in rows))},traces,s_traces


def measure(case,choice,ref):
    if choice.get("selection") is None:
        label="prediction_refused" if choice.get("baseline_exact") else "blocked"
        return {"network":case.name,"status":label,"selection":None,"reason":choice.get("reason","No common nominal pair."),
                "outputs":[{"output":o,"status":label,"alternative_qualified":False} for o in case.outputs]}
    rate,mode=choice["selection"];f,refs,ratios=ref
    impulse=np.zeros(direct.IMPULSE_SAMPLES);impulse[0]=1.
    inputs={"impulse":impulse,"nonimpulse":direct.series_nonimpulse_stimulus()}
    rows=[];traces={};s_traces={}
    for out in case.outputs:
        try:
            row,t,s=selected_output(case,out,rate,mode,f,refs[out],ratios[out],inputs)
            rows.append(row);traces[out]=t;s_traces[out]=s
        except (ValueError,RuntimeError,OSError,subprocess.SubprocessError,np.linalg.LinAlgError) as exc:
            rows.append({"output":out,"status":"blocked","reason":str(exc),"alternative_qualified":False})
    if set(traces)==set(case.outputs):
        orig=adaptive.conservation(traces,inputs,rate//48000,case.outputs)
        srows={};bound=len(case.outputs)*physical.JS_REFERENCE_LIMIT
        for label,x in inputs.items():
            wire=poly.decimate(poly.interpolate(x,rate//48000),rate//48000)
            total=np.sum([s_traces[o][label] for o in case.outputs],axis=0);last=case.outputs[-1]
            omitted=total-s_traces[last][label]
            perturbed,_=native.js_render(reference_source(case,last,rate,mode,perturbed=True),x,rate//48000)
            srows[label]={"sum_error":poly.peak(total,wire),"omission_error":poly.peak(omitted,wire),
                          "mutation_error":poly.peak(omitted+perturbed,wire),"sum_sha256":direct.trace_hash(total)}
            r=srows[label];r["qualified"]=r["sum_error"]<=bound;r["omission_refused"]=r["omission_error"]>bound;r["mutation_refused"]=r["mutation_error"]>bound
        s_ok=all(x["qualified"] for x in srows.values()) and all(any(x[k] for x in srows.values()) for k in ("omission_refused","mutation_refused"))
        cons={"status":"measured","original":orig,"S":srows,"S_bound":bound,"qualified":bool(orig["qualified"] and s_ok)}
    else:cons={"status":"blocked","qualified":False}
    return {"network":case.name,"selection":choice["selection"],"outputs":rows,"conservation":cons,
            "status":"measured" if all(r["status"]=="measured" for r in rows) else "incomplete",
            "original_qualified":bool(cons.get("original",{}).get("qualified",False) and all(r.get("original",{}).get("qualified",False) for r in rows)),
            "alternative_qualified":bool(cons["qualified"] and all(r["alternative_qualified"] for r in rows))}


def run(plan_out=None):
    cases=population();plans=[];refs={}
    for case in cases:
        try:
            baseline=rates.evaluate_network(case)
            if baseline["status"]!="measured":
                raise ValueError("Incomplete independent mapping baseline.")
            choice,ref=adaptive.plan(case,baseline)
            plans.append(choice);refs[case.name]=ref
        except (ValueError,RuntimeError,OSError,subprocess.SubprocessError,np.linalg.LinAlgError,KeyError) as exc:
            plans.append({"network":case.name,"selection":None,"reason":str(exc),"baseline_exact":False})
    raw=json.dumps(plans,indent=2,allow_nan=False)+"\n"
    if plan_out:Path(plan_out).write_text(raw)
    rows=[]
    for case,choice in zip(cases,plans,strict=True):
        try:rows.append(measure(case,choice,refs.get(case.name)))
        except (ValueError,RuntimeError,OSError,subprocess.SubprocessError,np.linalg.LinAlgError) as exc:
            rows.append({"network":case.name,"selection":choice.get("selection"),"status":"blocked","reason":str(exc),
                         "outputs":[{"output":o,"status":"blocked","alternative_qualified":False} for o in case.outputs]})
    return {"scope":"prospective independent holdout, no product admission","plan_sha256":sha256(raw.encode()).hexdigest(),
            "plans":plans,"status":"measured" if all(r["status"] in ("measured","prediction_refused") for r in rows) else "incomplete",
            "networks":rows}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--plan-out",type=Path);a=p.parse_args()
    report=run(a.plan_out);print(json.dumps(report,indent=2,allow_nan=False))
    raise SystemExit(0 if report["status"]=="measured" else 1)
