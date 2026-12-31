"""Actual joint six-input/two-output Vult for frozen open-detector 3/4 fits.

Factor each actual root population into two real sections, retaining the
right-half-plane zeros. Nominal and mapped reference verdicts stay separate.
Only both-input-bank patched, fixed fractions/normal states are exercised.
"""
import argparse
from hashlib import sha256
import itertools
import json
import math
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_mixer2_fit_holdout import qualified_fits
from scripts.check_len_mixer2_signal_fit import evaluate,SCALE_HZ,LIMITS,IDLE_LIMIT
from scripts.check_len_mixer2_vendor_open import vendor_deck,source_review,model_bytes,TL074_SHA,translate_linear_poly,ac_responses,FRACTIONS
from scripts.check_len_adder_discrete import render

RATES=(48000,384000)
FREQS=(125,500,1000,5000,10000,15000,20000,30000,40000)
N=4096
COVERAGE=40000


def pair_roots(roots):
    todo=sorted((complex(v) for v in roots),key=lambda v:(v.real,v.imag))
    real=[];pairs=[]
    while todo:
        v=todo.pop(0)
        if abs(v.imag)<1e-10:
            real.append(complex(v.real,0));continue
        matches=[i for i,w in enumerate(todo) if abs(w-v.conjugate())<=1e-9*max(1.,abs(v))]
        if len(matches)!=1:raise ValueError("Non-real-conjugate measured root population.")
        w=todo.pop(matches[0]);pairs.append((v,w))
    if len(real)%2:raise ValueError("Odd real root population.")
    pairs.extend((real[i],real[i+1]) for i in range(0,len(real),2))
    if len(pairs)!=2:raise ValueError("Require exactly two real sections.")
    return sorted(pairs,key=lambda p:max(abs(v) for v in p))


def polynomial(pair):
    p=np.asarray([1.,-(pair[0]+pair[1]),pair[0]*pair[1]],complex)
    if np.any(abs(p.imag)>1e-9):raise ValueError("Section not real.")
    return p.real


def sections(fit,rate):
    if rate not in RATES or fit.get("status")!="fit":raise ValueError("Require frozen measured fit/allowed rate.")
    b=np.asarray(fit["numerator"],float);a=np.asarray(fit["denominator"],float)
    digital=(fit.get("digital_proxy") is True and fit.get("denominator_changed") is False and rate==384000)
    expected_num=5 if digital else 4
    if b.shape!=(expected_num,) or a.shape!=(5,) or not np.isfinite(b).all() or not np.isfinite(a).all() or a[0]!=1 or not b[-1] or not a[-1]:
        raise ValueError("Require measured proper 3/4 or explicit fixed-denominator 4/4 candidate.")
    z=np.polynomial.polynomial.polyroots(b);p=np.polynomial.polynomial.polyroots(a)
    if len(z)!=expected_num-1 or len(p)!=4 or np.any(p.real>=0) or not np.isfinite(z).all() or not np.isfinite(p).all():
        raise ValueError("Invalid analog roots.")
    k=rate/(math.pi*SCALE_HZ)
    zd=(k+z)/(k-z);pd=(k+p)/(k-p)
    gain=(b[-1]/a[-1])*np.prod(k-z)/np.prod(k-p)
    if not np.isfinite(gain) or abs(gain.imag)>1e-9*max(abs(gain.real),1e-30) or gain.real==0 or np.any(abs(pd)>=1):
        raise ValueError("Invalid discrete gain or unstable pole.")
    zp=pair_roots(zd if digital else np.r_[zd,-1]);pp=pair_roots(pd)
    # Distribute signed gain to avoid a need for a small DC-value division.
    scale=math.sqrt(abs(float(gain.real)))
    return tuple((polynomial(zp[i])*scale*(math.copysign(1,float(gain.real)) if i==0 else 1),polynomial(pp[i])) for i in range(2))


def joint_source(fits,rail,q,patched,rate):
    if rail not in (12,15) or tuple(q) not in FRACTIONS or type(patched) is not bool or rate not in RATES:
        raise ValueError("Require fixed reviewed configuration.")
    lines=["// Frozen explicit open-detector finite mixer fit, not full device.",
           "fun route(x0:real,x1:real,x2:real,x3:real,x4:real,x5:real) {"]
    routes=[(driver,port) for driver in range(6) for port in ("out1","out2")
            if (rail,tuple(q),patched,driver,port) in fits]
    for i in range(len(routes)):
        for section in (0,1):
            lines.extend((f"  mem d{i}a{section};",f"  mem d{i}b{section};"))
    sums={"out1":[],"out2":[]}
    for i,(driver,port) in enumerate(routes):
        for j,(b,a) in enumerate(sections(fits[(rail,tuple(q),patched,driver,port)],rate)):
            x=f"x{driver}" if j==0 else f"q{i}_0";y=f"q{i}_{j}"
            lines.extend((f"  val {y} = {b[0]:.17e} * {x} + d{i}a{j};",
                          f"  d{i}a{j} = {b[1]:.17e} * {x} - {a[1]:.17e} * {y} + d{i}b{j};",
                          f"  d{i}b{j} = {b[2]:.17e} * {x} - {a[2]:.17e} * {y};"))
        sums[port].append(f"q{i}_1")
    lines.extend(("  return ("+" + ".join(sums["out1"])+", "+" + ".join(sums["out2"])+");","}",
                  "fun process(x:real):real { val (a,b)=route(x,0.0,0.0,0.0,0.0,0.0); return a; }",
                  "fun noteOn(note:int, velocity:int, channel:int) {}","fun noteOff(note:int, channel:int) {}",
                  "fun controlChange(control:int, value:int, channel:int) {}"))
    return "\n".join(lines)+"\n"


def verdict(v,target,active):
    if not active:
        e=float(max(abs(v),abs(target)));return {"idle_v":e,"pass":e<=IDLE_LIMIT}
    if min(abs(v),abs(target))<1e-15:return {"pass":False,"reason":"Near-zero active ratio."}
    ratio=v/target;g=float(abs(20*np.log10(abs(ratio))));p=float(abs(np.angle(ratio,deg=True)))
    return {"db":g,"deg":p,"pass":g<=LIMITS[0] and p<=LIMITS[1]}


def measure(directory,model_path):
    if source_review(directory)["coverage"]["observed_contact_count"]!=226:raise ValueError("Source ledger differs.")
    fits=qualified_fits();model=translate_linear_poly(model_bytes(model_path,TL074_SHA))
    cases=list(itertools.product((12,15),FRACTIONS,(False,True)))
    decks={f"{i}-{driver}":vendor_deck(model,(True,)*6,patched,q,driver,rail)
           for i,(rail,q,patched) in enumerate(cases) for driver in range(6)}
    rows=[];implementations=[];nyquist=[]
    for rate in RATES:
        freq=[f for f in FREQS if f<rate/2];nyquist.extend({"rate":rate,"hz":f} for f in FREQS if f>=rate/2)
        mapped=[float(rate/np.pi*np.tan(np.pi*f/rate)) for f in freq]
        grid=sorted(set(freq+[f for f in mapped if f<=COVERAGE]))
        actual=ac_responses(decks,grid,probes=("out1","out2"))
        angles=np.exp(-2j*np.pi*np.outer(np.asarray(freq)/rate,np.arange(N)))
        for i,(rail,q,patched) in enumerate(cases):
            source=joint_source(fits,rail,q,patched,rate);js,native=render(source,n=N)
            common={"rail_v":rail,"pot_resistance_fractions":q,"output1_patched":patched,"rate":rate}
            implementations.append({**common,"source_sha256":sha256(source.encode()).hexdigest(),
                "max_JS_native_impulse_v":float(np.max(abs(js-native))),
                "JS_final64_v":float(np.max(abs(js[:,-64:,:]))),"native_final64_v":float(np.max(abs(native[:,-64:,:])))})
            for drv in range(6):
                for j,port in enumerate(("out1","out2")):
                    key=(rail,q,patched,drv,port);active=key in fits;target=np.asarray(actual[f"{i}-{drv}"])
                    for ix,f in enumerate(freq):
                        row={**common,"driver":drv,"port":port,"active":active,"hz":f,"mapped_hz":mapped[ix]}
                        for name,trace in (("JS",js),("native",native)):
                            v=angles[ix]@trace[drv,:,j]
                            row[name+"_nominal"]=verdict(v,target[grid.index(f),j],active)
                            row[name+"_mapped"]=verdict(v,target[grid.index(mapped[ix]),j],active) if mapped[ix]<=COVERAGE else {"status":"outside_mapping_coverage"}
                        rows.append(row)
    return {"scope":"actual_joint_discrete_mixer2_open_detector_both_banks_patched_only","rates":RATES,"frequencies_hz":FREQS,
            "impulse_samples":N,"fit_order":[3,4],"limits_db_deg":LIMITS,"idle_limit_v":IDLE_LIMIT,
            "implementations":implementations,"nyquist_refusals":nyquist,"observations":rows,
            "actual_detector_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl074",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074),separators=(",",":"),allow_nan=False))
