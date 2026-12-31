"""Held-out one-pole approximation of the separately translated TL074 reference.

This is an analog fitting diagnostic, not a generated DSP or physical match.
The training and held-out frequencies are disjoint and not adjusted on failure.
"""
import argparse
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_buff_mult_tl074 import verified_inputs,translate_linear_poly,deck,PROBES
from scripts.spice_decks import ac_responses

TRAIN=(20,1000,20000)
HOLDOUT=(125,500,2000,5000,10000,15000,30000,40000)
GAIN_LIMIT_DB=.001
PHASE_LIMIT_DEG=.05


def fit_one_pole(frequencies,response):
    """Fit real reciprocal H(jw)=a+jwb with gain=1/a and pole=a/b."""
    w=2*np.pi*np.asarray(frequencies,dtype=float)
    h=np.asarray(response,dtype=complex)
    if len(w)!=len(h) or not len(w) or not np.isfinite(h).all() or np.any(np.abs(h)<1e-12):
        raise ValueError("Incomplete or singular training response.")
    inv=1/h
    a=float(np.mean(inv.real))
    b=float(w@inv.imag/(w@w))
    if not np.isfinite(a+b) or a<=0 or b<=0:
        raise ValueError("Unstable or nonpositive fitted model.")
    return 1/a,a/b/(2*np.pi)


def run_fit(model):
    variants={f"{rail}-{side}":deck(model,(True,True),side,rail) for rail in (12,15) for side in (0,1)}
    train=ac_responses(variants,TRAIN,probes=PROBES)
    hold=ac_responses(variants,HOLDOUT,probes=PROBES)
    results=[]
    for rail in (12,15):
        for side in (0,1):
            t=np.asarray(train[f"{rail}-{side}"])
            h=np.asarray(hold[f"{rail}-{side}"])
            for i in range(side*3,side*3+3):
                ht=t[:,i+2]/t[:,side]; hh=h[:,i+2]/h[:,side]
                gain,pole_hz=fit_one_pole(TRAIN,ht)
                predicted=gain/(1+1j*np.asarray(HOLDOUT)/pole_hz)
                error=predicted/hh
                g=float(np.max(np.abs(20*np.log10(np.abs(error)))))
                p=float(np.max(np.abs(np.angle(error,deg=True))))
                results.append({"rail_v":rail,"output":i+1,"gain":gain,"pole_hz":pole_hz,
                                "max_holdout_gain_error_db":g,"max_holdout_phase_error_deg":p,
                                "holdout_pass":g<=GAIN_LIMIT_DB and p<=PHASE_LIMIT_DEG})
    return {"scope":"translated_macro_analog_fit_only","training_hz":TRAIN,"holdout_hz":HOLDOUT,
            "gain_limit_db":GAIN_LIMIT_DB,"phase_limit_deg":PHASE_LIMIT_DEG,
            "fits":results,"passed":sum(r["holdout_pass"] for r in results),"total":len(results),
            "original_vendor_model_qualified":False,"DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--schematic",required=True,type=Path);p.add_argument("--model",required=True,type=Path)
    a=p.parse_args();_,model=verified_inputs(a.schematic,a.model)
    print(json.dumps(run_fit(translate_linear_poly(model)),indent=2,allow_nan=False))
