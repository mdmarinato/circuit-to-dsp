"""Circuit-independent bilinear SOS mapping of frozen Filter2 output candidate.

Mathematical mapping only; evaluate on the exact actual CP362 nominal holdout
and at the mapped analog frequency separately. No compiled or physical claim.
"""
import json
from hashlib import sha256
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_filter2_fit_holdout import selected,key,FREQS,FIT_SHA
from scripts.check_len_filter2_output_fit import SCALE_HZ,LIMITS,evaluate
HOLDOUT_SHA="ce8e1ccad4929c5624798bd41ef299d474978d0c221f320b989dc2b1bf15f793"
RATES=(48000,192000,384000)
def pair_roots(roots):
    remain=sorted([complex(v) for v in roots],key=lambda z:(abs(z),z.real,z.imag))
    real=[];pairs=[]
    while remain:
        a=remain.pop(0)
        if abs(a.imag)<1e-12:real.append(complex(a.real,0));continue
        if not remain:raise ValueError("Unpaired conjugate root.")
        i=min(range(len(remain)),key=lambda i:abs(remain[i]-a.conjugate()));b=remain.pop(i)
        if abs(b-a.conjugate())>1e-9*max(1,abs(a)):raise ValueError("Conjugate identity differs.")
        mean=(a+b.conjugate())/2;pairs.append((mean,mean.conjugate()))
    if len(real)%2:raise ValueError("Unpaired real root.")
    pairs.extend(tuple(real[i:i+2]) for i in range(0,len(real),2))
    return sorted(pairs,key=lambda p:max(abs(z) for z in p))
def sos(fit,rate):
    if rate not in RATES:raise ValueError("Unknown exact stable mapping.")
    return _sos_at_rate(fit,rate)
def _sos_at_rate(fit,rate):
    if fit["status"]!="fit":raise ValueError("Unknown exact stable mapping.")
    b=np.asarray(fit["numerator"],dtype=float);a=np.asarray(fit["denominator"],dtype=float)
    if b.shape!=(6,) or a.shape!=(7,) or a[0]!=1 or b[-1]==0 or a[-1]==0:raise ValueError("Unexpected fit order.")
    z=np.polynomial.polynomial.polyroots(b);p=np.polynomial.polynomial.polyroots(a)
    if len(z)!=5 or len(p)!=6 or np.any(p.real>=0):raise ValueError("Unstable or missing analog poles.")
    k=rate/(np.pi*SCALE_HZ)
    zd=(k+z)/(k-z);pd=(k+p)/(k-p)
    if not np.isfinite(zd).all() or not np.isfinite(pd).all() or np.any(abs(pd)>=1):raise ValueError("Unstable digital mapping.")
    gain=(b[-1]/a[-1])*np.prod(k-z)/np.prod(k-p)
    if abs(gain.imag)>1e-10*max(abs(gain.real),1e-12):raise ValueError("Complex gain.")
    zz=pair_roots(np.r_[zd,-1]);pp=pair_roots(pd)
    sections=[]
    for i,(zeros,poles) in enumerate(zip(zz,pp)):
        num=np.poly(zeros);den=np.poly(poles)
        if np.max(abs(num.imag))+np.max(abs(den.imag))>1e-10:raise ValueError("Nonreal section.")
        bsec=num.real*(gain.real if i==0 else 1.);asec=den.real
        sections.append([*bsec.tolist(),*asec.tolist()])
    return sections
def response(sections,frequency,rate):
    x=np.exp(-2j*np.pi*np.asarray(frequency)/rate)
    h=np.ones(len(x),complex)
    for b0,b1,b2,a0,a1,a2 in sections:h*=(b0+b1*x+b2*x*x)/(a0+a1*x+a2*x*x)
    return h
def compare(v,t):
    ratio=v/t;db=float(np.max(abs(20*np.log10(abs(ratio)))));deg=float(np.max(abs(np.angle(ratio,deg=True))))
    return {"max_db":db,"max_deg":deg,"pass":db<=LIMITS[0] and deg<=LIMITS[1]}
def measure():
    raw=(ROOT/"database/source-revision-audits/len-filter2-fit-holdout-362.json").read_bytes()
    if sha256(raw).hexdigest()!=HOLDOUT_SHA:raise ValueError("Exact actual holdout receipt differs.")
    receipt=json.loads(raw);fits=selected();rows=[]
    for v in receipt["rows"]:
        k=key(v);f=fits[k];target=np.array([complex(*z) for z in v["actual_AC_v"]])
        for rate in RATES:
            sections=sos(f,rate);mapped=rate/np.pi*np.tan(np.pi*np.asarray(FREQS)/rate)
            y=response(sections,FREQS,rate);analog=evaluate(f,mapped)
            # Match the exact analog fit at bilinear mapped frequency; separate nominal actual reference.
            err=float(np.max(abs(y/analog-1)))
            rows.append({"channel":k[0],"mode":k[1],"frequency_resistance_fraction":k[2],"Q_resistance_fraction":k[3],
                         "rate_hz":rate,"sections":sections,"mapped_relative_error":err,"mapped_pass":err<=1e-6,
                         "nominal_actual":compare(y,target)})
    return {"scope":"mathematical_fixed_filter2_bilinear_SOS_mapping_only","fit_receipt_sha256":FIT_SHA,
            "holdout_receipt_sha256":HOLDOUT_SHA,"rates_hz":RATES,"frequencies_hz":FREQS,"limits_db_deg":LIMITS,
            "rows":rows,"compiled_DSP_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":print(json.dumps(measure(),separators=(",",":"),allow_nan=False))
