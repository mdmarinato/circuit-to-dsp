"""Independent Decimal attribution of the frozen common-rate JS refusals."""
import argparse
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

PRIOR_SHA="50e26b1964a2b3943df30fafeaa973d88cb18c706e17dca267bf0d1579eb7170"
RATE=384000
FACTOR=8
MODE="ordinary"
REFUSED=(("higher_q_rlc:0","C"),("higher_q_rlc:0","L"),("higher_q_rlc:4","C"),("higher_q_rlc:4","L"))
CONTROLS=(("higher_q_rlc:1","C"),("higher_q_rlc:1","L"),("higher_q_rlc:0","R"),("higher_q_rlc:4","R"))
LIMIT=1e-13


def prior_map(path):
    raw=Path(path).read_bytes()
    if sha256(raw).hexdigest()!=PRIOR_SHA:
        raise ValueError("Expected the exact checkpoint 122 report.")
    data=json.loads(raw)
    rows={(n["network"],o["output"]):(n["selection"],o) for n in data["networks"] for o in n["outputs"]}
    if data["status"]!="measured" or len(rows)!=40:
        raise ValueError("Incomplete checkpoint 122 population.")
    for key in REFUSED+CONTROLS:
        selection,o=rows[key]
        if selection!=[RATE,MODE] or o["status"]!="measured" or bool(o["qualified"])!=(key in CONTROLS):
            raise ValueError("Frozen selected controls differ.")
    return rows


def coefficients(case,output,rounded):
    if case.inductance is None or output not in case.outputs:
        raise ValueError("Expected the frozen RLC observation.")
    if rounded:
        b,a=rates.coefficients(case,output,RATE,MODE)
        return [Decimal.from_float(float(x)) for x in b],[Decimal.from_float(float(x)) for x in a]
    r,l,c=map(Decimal.from_float,(case.resistance,case.inductance,case.capacitance))
    k=Decimal(2*RATE);p=r*c*k;q=l*c*k*k
    a=[1+p+q,2-2*q,1-p+q]
    b={"C":[Decimal(1),Decimal(2),Decimal(1)],"R":[p,Decimal(0),-p],"L":[q,-2*q,q]}[output]
    return [x/a[0] for x in b],[x/a[0] for x in a]


def decimal_trace(high,case,output,rounded,precision):
    with localcontext() as ctx:
        ctx.prec=precision
        b,a=coefficients(case,output,rounded)
        y1=y2=x1=x2=Decimal(0)
        out=np.empty(len(high),dtype=float)
        for i,v in enumerate(high):
            x=Decimal.from_float(float(v))
            y=b[0]*x+b[1]*x1+b[2]*x2-a[1]*y1-a[2]*y2
            out[i]=float(y)
            y2,y1=y1,y;x2,x1=x1,x
    if not np.isfinite(out).all():
        raise ValueError("Nonfinite Decimal reference.")
    return out


def decimate_extended(high):
    if np.finfo(np.longdouble).eps>=np.finfo(float).eps:
        raise ValueError("Extended precision unavailable.")
    if len(high)%FACTOR:
        raise ValueError("Incomplete high-rate frames.")
    taps=np.asarray(direct.taps(FACTOR),dtype=np.longdouble)
    raw=np.convolve(np.asarray(high,dtype=np.longdouble),taps,mode="full")[:len(high)]
    return raw[::FACTOR]


def peak(x):
    return float(np.max(abs(x)))


def residuals(j,c,d,r):
    j=np.asarray(j,dtype=np.longdouble);c=np.asarray(c,dtype=np.longdouble)
    layers={"R_minus_D":r-d,"J_minus_R":j-r,"C_minus_D":c-d,"C_minus_J":c-j,"C_minus_R":c-r}
    closure=layers["C_minus_J"]-(layers["C_minus_D"]-layers["R_minus_D"]-layers["J_minus_R"])
    index=int(np.argmax(abs(layers["C_minus_J"])))
    return {"peak":{k:peak(v) for k,v in layers.items()},"J_minus_D_peak":peak(j-d),
            "closure_peak":peak(closure),"worst_sample":index,
            "worst_signed":{k:float(v[index]) for k,v in layers.items()},
            "original_gate_ok":peak(layers["C_minus_J"])<=physical.JS_REFERENCE_LIMIT}


def measure(case,output,prior):
    ref=rates.diagnostic_source(case,output,RATE,MODE)
    source=feedback.shaped_source(case,output,RATE,MODE,"all")
    if sha256(source.encode()).hexdigest()!=prior["identity"]["source_sha256"]:
        raise ValueError("Candidate source identity changed.")
    impulse=np.zeros(direct.IMPULSE_SAMPLES);impulse[0]=1.
    rows=[]
    for label,x in (("impulse",impulse),("nonimpulse",direct.series_nonimpulse_stimulus())):
        j,_=native.js_render(ref,x,FACTOR)
        c,compiler=native.js_render(source,x,FACTOR)
        if (direct.trace_hash(j)!=prior[label]["original_js_sha256"] or
            direct.trace_hash(c)!=prior[label]["js_sha256"] or compiler!=prior["js_compiler_sha256"]):
            raise ValueError("Frozen compiled JS trace or compiler identity changed.")
        high=poly.interpolate(x,FACTOR)
        d70=decimal_trace(high,case,output,False,70);d90=decimal_trace(high,case,output,False,90)
        r70=decimal_trace(high,case,output,True,70);r90=decimal_trace(high,case,output,True,90)
        d=decimate_extended(d70);r=decimate_extended(r70)
        dp=peak(d-decimate_extended(d90));rp=peak(r-decimate_extended(r90))
        high_delta=max(peak(d70-d90),peak(r70-r90))
        result=residuals(j,c,d,r)
        result.update({"stimulus":label,"input_sha256":direct.trace_hash(x),"high_input_sha256":direct.trace_hash(high),
                       "original_sha256":direct.trace_hash(j),"candidate_sha256":direct.trace_hash(c),
                       "D_sha256":direct.trace_hash(d),"R_sha256":direct.trace_hash(r),
                       "D_high_sha256":direct.trace_hash(d70),"R_high_sha256":direct.trace_hash(r70),
                       "decimal_repeat_D":dp,"decimal_repeat_R":rp,"decimal_repeat_high":high_delta,
                       "reliable":bool(max(dp,rp,high_delta,result["closure_peak"])<=LIMIT)})
        if label=="impulse":
            f=rates.frequency_grid(case);theory=direct.multirate_theory(case,output,f,FACTOR,MODE)
            result["spectral_D"]=rates.errors(direct.dtft(np.asarray(d,dtype=float),f,direct.BASE_RATE),theory)
            result["spectral_R"]=rates.errors(direct.dtft(np.asarray(r,dtype=float),f,direct.BASE_RATE),theory)
            result["spectral_ok"]=bool(rates.within_implementation_limits(result["spectral_D"]) and rates.within_implementation_limits(result["spectral_R"]))
            result["reliable"] &= result["spectral_ok"]
        rows.append(result)
    return {"status":"measured","original_gate_ok":all(x["original_gate_ok"] for x in rows),
            "reliable":all(x["reliable"] for x in rows),"stimuli":rows}


def run(path):
    prior=prior_map(path);cases={c.name:c for c in rates.population()};rows=[]
    for network,output in REFUSED+CONTROLS:
        row={"network":network,"output":output,"prior_refused":(network,output) in REFUSED}
        try:row.update(measure(cases[network],output,prior[(network,output)][1]["result"]))
        except (ValueError,RuntimeError,OSError,subprocess.SubprocessError,np.linalg.LinAlgError) as exc:
            row.update(status="blocked",reason=str(exc),reliable=False)
        rows.append(row)
    complete=all(r["status"]=="measured" and r["reliable"] and r["original_gate_ok"]!=r["prior_refused"] for r in rows)
    return {"scope":"high-precision JS error attribution, original gate retained","prior_sha256":PRIOR_SHA,
            "status":"measured" if complete else "incomplete","rows":rows}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--prior",required=True,type=Path)
    a=p.parse_args();report=run(a.prior);print(json.dumps(report,indent=2,allow_nan=False))
    raise SystemExit(0 if report["status"]=="measured" else 1)
