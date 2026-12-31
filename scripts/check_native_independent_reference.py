"""Prospective stable independent physical reference (diagnostic only)."""
import argparse
from dataclasses import replace
from decimal import Decimal, localcontext
from hashlib import sha256
import json
from pathlib import Path
import subprocess

import numpy as np
from scripts import check_nominal_rate_fidelity as rates
from scripts import check_native_polyphase_host as native
from scripts import check_oversampled_host_fidelity as direct
from scripts import check_polyphase_host_fidelity as poly
from scripts import check_native_quantization_feedback as feedback
from scripts import check_native_physical_state_precision as physical
from scripts import check_native_adaptive_rate as adaptive

PRIOR_SHA="50e26b1964a2b3943df30fafeaa973d88cb18c706e17dca267bf0d1579eb7170"


def reference_source(case,output,rate,*,perturbed=False):
    """Direct implicit trapezoid solve, using physical voltage/current states."""
    if output not in case.outputs or rate not in (192000,384000):
        raise ValueError("Frozen ordinary common-rate reference required.")
    if perturbed:
        case=replace(case,resistance=case.resistance*1.01)
    literal=lambda x: f"({x:.16e})"
    k=2.*rate;r=case.resistance;c=case.capacitance
    lines=[f"// Independent diagnostic physical reference {case.name} {output} {rate}.",
           "fun filter_sample(x:real, setting:real) : real {",
           "  mem voltage;","  mem previous_input;","  val u = x + previous_input;"]
    if case.inductance is None:
        h=1./(k*r*c)
        lines.append(f"  val next_v = ({literal(1.-h)} * voltage + {literal(h)} * u) / {literal(1.+h)};")
        observation="next_v" if output=="C" else "x - next_v"
    else:
        l=case.inductance;kl=k*l;inv_kc=1./(k*c)
        lines.extend(["  mem current;",
                      f"  val sum_i = (u - 2.0 * voltage + {literal(2.*kl)} * current) / {literal(kl+r+inv_kc)};",
                      "  val next_i = sum_i - current;",
                      f"  val next_v = voltage + {literal(inv_kc)} * sum_i;",
                      f"  val resistive = {literal(r)} * next_i;",
                      "  current = next_i;"])
        observation={"C":"next_v","R":"resistive","L":"x - next_v - resistive"}[output]
    lines.extend(("  voltage = next_v;","  previous_input = x;",f"  return {observation};","}",
                  "fun process(x:real) : real { return filter_sample(x, 1.0); }",
                  "fun noteOn(note:int, velocity:int, channel:int) {}",
                  "fun noteOff(note:int, channel:int) {}",
                  "fun controlChange(control:int, value:int, channel:int) {}"))
    return "\n".join(lines)+"\n"


def prior_map(path):
    raw=Path(path).read_bytes()
    if sha256(raw).hexdigest()!=PRIOR_SHA:
        raise ValueError("Expected exact checkpoint 122 report.")
    data=json.loads(raw)
    networks={n["network"]:n for n in data["networks"]}
    cases=rates.population()
    if (data["status"]!="measured" or data["qualification"]!="refused" or len(networks)!=15 or
        set(networks)!={c.name for c in cases} or sum(len(n["outputs"]) for n in networks.values())!=40 or
        sum(o["qualified"] for n in networks.values() for o in n["outputs"])!=36):
        raise ValueError("Frozen cohort differs.")
    for case in cases:
        n=networks[case.name]
        if n["selection"]!=[192000 if case.inductance is None else 384000,"ordinary"] or set(o["output"] for o in n["outputs"])!=set(case.outputs):
            raise ValueError("Frozen rate or oriented output differs.")
        if not all(o["status"]=="measured" for o in n["outputs"]):
            raise ValueError("Incomplete frozen result.")
    return networks


def decimal_coefficients(case,output,rate):
    if output not in case.outputs or rate not in (192000,384000):
        raise ValueError("Frozen rate/observation required.")
    r=Decimal.from_float(case.resistance);c=Decimal.from_float(case.capacitance)
    k=Decimal(2*rate);p=r*c*k
    if case.inductance is None:
        a=[1+p,1-p]
        b={"C":[Decimal(1),Decimal(1)],"R":[p,-p]}[output]
    else:
        q=Decimal.from_float(case.inductance)*c*k*k
        a=[1+p+q,2-2*q,1-p+q]
        b={"C":[Decimal(1),Decimal(2),Decimal(1)],"R":[p,Decimal(0),-p],"L":[q,-2*q,q]}[output]
    return [x/a[0] for x in b],[x/a[0] for x in a]


def decimal_trace(high,case,output,rate,precision):
    with localcontext() as ctx:
        ctx.prec=precision
        b,a=decimal_coefficients(case,output,rate)
        x1=x2=y1=y2=Decimal(0)
        out=np.empty(len(high),dtype=float)
        for i,value in enumerate(high):
            x=Decimal.from_float(float(value))
            y=b[0]*x+b[1]*x1-a[1]*y1
            if len(a)==3:
                y+=b[2]*x2-a[2]*y2
            out[i]=float(y)
            y2,y1=y1,y;x2,x1=x1,x
    if not np.isfinite(out).all():
        raise ValueError("Nonfinite Decimal trace.")
    return out


def extended_decimate(high,factor):
    if np.finfo(np.longdouble).eps>=np.finfo(float).eps:
        raise ValueError("Extended precision unavailable.")
    if factor not in (4,8) or len(high)%factor:
        raise ValueError("Complete frozen high-rate frames required.")
    return np.convolve(np.asarray(high,dtype=np.longdouble),np.asarray(direct.taps(factor),dtype=np.longdouble),
                       mode="full")[:len(high):factor]


def peak(x):
    return float(np.max(np.abs(x)))


def compare_reference(case,output,rate,prior,reference,ratio,f,inputs):
    # Repeat the complete original selected measurement including actual
    # native source/trace identity, nominal response, and state witness.
    old,traces=adaptive.measure_output(case,output,rate,"ordinary",f,reference,ratio,inputs)
    old_exact=old==prior
    if not old_exact:
        raise ValueError("Checkpoint 122 original row not reproduced exactly.")
    fact=rate//direct.BASE_RATE
    source=reference_source(case,output,rate)
    candidate=feedback.shaped_source(case,output,rate,"ordinary","all")
    rows=[];s_traces={}
    for label,x in inputs.items():
        s,sh=native.js_render(source,x,fact)
        c,ch=native.js_render(candidate,x,fact)
        if (direct.trace_hash(c)!=prior["result"][label]["js_sha256"] or ch!=prior["result"]["js_compiler_sha256"]
            or direct.trace_hash(traces[label]["native"])!=prior["result"][label]["native_sha256"]
            or direct.trace_hash(traces[label]["original"])!=prior["result"][label]["original_js_sha256"]):
            raise ValueError("Original or candidate trace identity mismatch.")
        high=poly.interpolate(x,fact)
        high70=decimal_trace(high,case,output,rate,70)
        high90=decimal_trace(high,case,output,rate,90)
        d=extended_decimate(high70,fact);d90=extended_decimate(high90,fact)
        convergence=max(peak(high70-high90),peak(d-d90))
        s_d=peak(np.asarray(s,dtype=np.longdouble)-d)
        c_s=poly.peak(c,s);n_s=poly.peak(traces[label]["native"],s)
        row={"stimulus":label,"S_sha256":direct.trace_hash(s),"S_compiler_sha256":sh,
             "D_sha256":direct.trace_hash(d),"high_input_sha256":direct.trace_hash(high),
             "D_high_sha256":direct.trace_hash(high70),"decimal_repeat":convergence,
             "S_minus_D":s_d,"C_minus_S":c_s,"native_minus_S":n_s,
             "J_minus_S":poly.peak(traces[label]["original"],s),
             "qualified":bool(convergence<=1e-13 and s_d<=physical.JS_REFERENCE_LIMIT and
                              c_s<=physical.JS_REFERENCE_LIMIT and n_s<=native.NATIVE_WAVEFORM_V)}
        if label=="impulse":
            expected=direct.multirate_theory(case,output,f,fact,"ordinary")
            row["S_frequency_errors"]=rates.errors(direct.dtft(s,f,direct.BASE_RATE),expected)
            row["D_frequency_errors"]=rates.errors(direct.dtft(np.asarray(d,dtype=float),f,direct.BASE_RATE),expected)
            row["S_tail"]=peak(s[-256:]);row["D_tail"]=peak(d[-256:])
            row["spectral_ok"]=bool(rates.within_implementation_limits(row["S_frequency_errors"]) and
                                    rates.within_implementation_limits(row["D_frequency_errors"]) and
                                    max(row["S_tail"],row["D_tail"])<=direct.TAIL_LIMIT)
            row["qualified"] &= row["spectral_ok"]
        rows.append(row);s_traces[label]=s
        traces[label]["S"]=s
    old_result=old["result"]
    other_gates=bool(old_result["native_frequency_ok"] and old_result["native_waveform_ok"] and
                     rates.within_implementation_limits(old_result["js_frequency_errors"]) and
                     old_result["js_tail"]<=direct.TAIL_LIMIT and old_result["meets_nominal_target"] and old["state"]["qualified"])
    qualified=bool(other_gates and all(r["qualified"] for r in rows))
    return {"output":output,"status":"measured","original_qualified":prior["qualified"],"original_exact":old_exact,
            "previous_other_gates":other_gates,"stimuli":rows,"alternative_qualified":qualified},s_traces,traces


def conservation(case,rate,inputs,s_traces,all_traces):
    if set(s_traces)!=set(case.outputs) or set(all_traces)!=set(case.outputs):
        raise ValueError("Incomplete oriented observations.")
    bound=len(case.outputs)*physical.JS_REFERENCE_LIMIT
    rows={}
    for label,x in inputs.items():
        wire=poly.decimate(poly.interpolate(x,rate//direct.BASE_RATE),rate//direct.BASE_RATE)
        total=np.sum([s_traces[o][label] for o in case.outputs],axis=0)
        last=case.outputs[-1]
        mutation,mh=native.js_render(reference_source(case,last,rate,perturbed=True),x,rate//direct.BASE_RATE)
        omitted=total-s_traces[last][label]
        changed=omitted+mutation
        gap=poly.peak(total,wire);omit_gap=poly.peak(omitted,wire)
        mutation_gap=poly.peak(changed,wire);mutation_output_delta=poly.peak(mutation,s_traces[last][label])
        rows[label]={"S_sum_sha256":direct.trace_hash(total),"wire_sha256":direct.trace_hash(wire),
                     "S_sum_error":gap,"omitted_error":omit_gap,"perturbed_sum_error":mutation_gap,
                     "perturbed_output_delta":mutation_output_delta,"perturbed_compiler_sha256":mh,
                     "qualified":gap<=bound,"omission_refused":omit_gap>bound,
                     "resistance_refused":mutation_gap>bound and mutation_output_delta>physical.JS_REFERENCE_LIMIT}
    original=adaptive.conservation(all_traces,inputs,rate//direct.BASE_RATE,case.outputs)
    return {"status":"measured","bound":bound,"stimuli":rows,"original_conservation":original,
            "qualified":bool(all(r["qualified"] for r in rows.values()) and
                             all(any(r[k] for r in rows.values()) for k in ("omission_refused","resistance_refused")) and
                             original["qualified"])}


def measure(case,prior):
    rate,mode=prior["selection"]
    if mode!="ordinary":
        raise ValueError("Only frozen ordinary selection.")
    f,refs,ratios=direct.nominal_reference(case)
    impulse=np.zeros(direct.IMPULSE_SAMPLES);impulse[0]=1.
    inputs={"impulse":impulse,"nonimpulse":direct.series_nonimpulse_stimulus()}
    rows=[];s_traces={};traces={}
    for output in case.outputs:
        old=next(o for o in prior["outputs"] if o["output"]==output)
        try:
            row,s,t=compare_reference(case,output,rate,old,refs[output],ratios[output],f,inputs)
            rows.append(row);s_traces[output]=s;traces[output]=t
        except (ValueError,RuntimeError,OSError,subprocess.SubprocessError,np.linalg.LinAlgError) as exc:
            rows.append({"output":output,"status":"blocked","reason":str(exc),"original_qualified":old["qualified"],
                         "alternative_qualified":False})
    try:
        summed=conservation(case,rate,inputs,s_traces,traces)
        if summed["original_conservation"]!=prior["conservation"]:
            raise ValueError("Original conservation not reproduced exactly.")
    except (ValueError,RuntimeError,OSError,subprocess.SubprocessError) as exc:
        summed={"status":"blocked","reason":str(exc),"qualified":False}
    return {"network":case.name,"selection":prior["selection"],"original_qualified":prior["qualified"],
            "status":"measured" if all(o["status"]=="measured" for o in rows) and summed["status"]=="measured" else "incomplete",
            "outputs":rows,"conservation":summed,
            "alternative_qualified":bool(all(o["alternative_qualified"] for o in rows) and summed["qualified"])}


def run(path):
    prior=prior_map(path)
    rows=[]
    for case in rates.population():
        try:rows.append(measure(case,prior[case.name]))
        except (ValueError,RuntimeError,OSError,subprocess.SubprocessError) as exc:
            rows.append({"network":case.name,"status":"blocked","reason":str(exc),"original_qualified":prior[case.name]["qualified"],
                         "outputs":[{"output":o["output"],"original_qualified":o["qualified"],"status":"blocked","alternative_qualified":False} for o in prior[case.name]["outputs"]],
                         "alternative_qualified":False})
    return {"scope":"independent stable JS reference alternative diagnostic, original history retained",
            "prior_sha256":PRIOR_SHA,"status":"measured" if all(n["status"]=="measured" for n in rows) else "incomplete",
            "original_qualified":sum(o["original_qualified"] for n in rows for o in n["outputs"]),
            "alternative_qualified":sum(o["alternative_qualified"] for n in rows for o in n["outputs"]),
            "networks":rows}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--prior",required=True,type=Path)
    a=p.parse_args();report=run(a.prior)
    print(json.dumps(report,indent=2,allow_nan=False))
    raise SystemExit(0 if report["status"]=="measured" else 1)
