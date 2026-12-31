"""Frozen causal host residual attribution, including passing controls.

No retuning or threshold changes. Multiplicative complex ratios split the
nominal error into frequency mapping, analog fit, and remaining actual
host/arithmetic terms. The last term is not a separate aliasing certificate.
"""
import argparse
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_attenuverter_host import (BASE,FACTOR,N,harness,js_render,js_compile,native_executable,native_render,
    source_review,audit,qualified_fits,translate_linear_poly,model_bytes,TL074_SHA,vendor_deck,ac_responses,joint_source,LIMITS)
from scripts.check_len_attenuverter_signal_fit import evaluate

FREQS=(1000,15000,20000)
MASK=(True,False,False)
FRACTIONS=(.1,.9)
RATE=BASE*FACTOR


def mapped_frequency(f):
    return float(RATE/np.pi*np.tan(np.pi*f/RATE))


def signed_ratio(r):
    if not np.isfinite(r) or abs(r)==0:raise ValueError("Invalid complex ratio")
    return {"complex":[float(r.real),float(r.imag)],"signed_db":float(20*np.log10(abs(r))),"signed_deg":float(np.angle(r,deg=True))}


def decompose(actual,nominal,mapped,fit_mapped):
    if min(abs(v) for v in (nominal,mapped,fit_mapped,actual))<1e-15:
        raise ValueError("Near-zero complex attribution not qualified")
    ratios=(mapped/nominal,fit_mapped/mapped,actual/fit_mapped)
    total=actual/nominal
    return {"mapping":signed_ratio(ratios[0]),"frozen_analog_fit":signed_ratio(ratios[1]),
            "remaining_host_and_arithmetic":signed_ratio(ratios[2]),"total":signed_ratio(total),
            "closure_abs":float(abs(np.prod(ratios)-total)),
            "original_pass":bool(abs(20*np.log10(abs(total)))<=LIMITS[0] and abs(np.angle(total,deg=True))<=LIMITS[1])}


def measure(directory,model_path):
    audit(source_review(directory)["ledger"]);fits=qualified_fits()
    model=translate_linear_poly(model_bytes(model_path,TL074_SHA))
    mapped=[mapped_frequency(f) for f in FREQS];grid=sorted(set(FREQS+tuple(mapped)))
    refs=ac_responses({str(rail):vendor_deck(model,MASK,FRACTIONS,1,rail) for rail in (12,15)},grid,probes=("out1","out2"))
    x=np.zeros((N,2));x[0,0]=1.;angle=np.exp(-2j*np.pi*np.outer(np.asarray(FREQS)/BASE,np.arange(N)))
    rows=[]
    for rail in (12,15):
        src=joint_source(fits,rail,MASK,FRACTIONS,RATE);js=js_compile(src)
        # Both enabled source basis contributions to the second output sum.
        modeled=sum(evaluate(fits[(rail,FRACTIONS,False,side,2)],mapped) for side in (1,2))
        with native_executable(src,RATE,harness=harness()) as (exe,identity):
            native=native_render(exe,x);nw=native_render(exe,x,wire=True)
            jx=js_render(js,x);jw=js_render(js,x,wire=True)
            ref=np.asarray(refs[str(rail)])
            for i,(f,m) in enumerate(zip(FREQS,mapped)):
                nom=ref[grid.index(f),1];mp=ref[grid.index(m),1]
                jv=(angle[i]@jx[:,1])/(angle[i]@jw[:,1]);nv=(angle[i]@native[:,1])/(angle[i]@nw[:,1])
                rows.append({"rail_v":rail,"nominal_hz":f,"mapped_hz":m,"JS":decompose(jv,nom,mp,modeled[i]),
                             "native":decompose(nv,nom,mp,modeled[i]),"identities":identity})
    return {"scope":"frozen_fixed_mask_host_complex_residual_attribution","mask":MASK,"gain_fraction":FRACTIONS,"driver":1,"output":2,
            "base_rate":BASE,"factor":FACTOR,"limits_db_deg":LIMITS,"results":rows,"retuned":False,
            "whole_circuit_DSP_qualified":False,"actual_reference_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl074",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074),indent=2,allow_nan=False))
