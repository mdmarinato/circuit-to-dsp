"""Fit independently measured loaded output impedance at disjoint frequencies.

The 4 candidate orders and limits are fixed, no fitting on holdout values.
This fits a complex AC port diagnostic, not a generated DSP or physical model.
"""
import argparse
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_adder_signal_reference import checked_source,model_bytes,TL072_SHA,TL074_SHA,PROBES,LOADS
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.check_len_adder_output_loading import injection
from scripts.spice_decks import ac_responses

TRAIN=(25,90,350,1400,5700,17000,36000)
HOLDOUT=(75,250,750,2500,7500,12500,25000,39000)
SCALE_HZ=40000
ORDERS=((1,0),(2,0),(2,1),(3,2))
ABS_LIMIT_OHM=.001
REL_LIMIT=.001


def fit(frequency,z,n,d):
    f=np.asarray(frequency,dtype=float);h=np.asarray(z,dtype=complex)
    if (f.ndim!=1 or h.shape!=f.shape or not np.isfinite(f).all() or np.any(f<=0)
            or not np.isfinite(h).all() or len(set(f))!=len(f) or (n,d) not in ORDERS):
        raise ValueError("Invalid impedance fit population.")
    s=1j*f/SCALE_HZ
    a=np.column_stack([*(s**i for i in range(n+1)),*(-h*s**i for i in range(1,d+1))])
    m=np.vstack((a.real,a.imag));target=np.r_[h.real,h.imag]
    x,_,rank,_=np.linalg.lstsq(m,target,rcond=None)
    if rank!=m.shape[1] or not np.isfinite(x).all():
        return {"status":"rank_deficient","rank":int(rank)}
    b=x[:n+1];den=np.r_[1.,x[n+1:]]
    p=np.polynomial.polynomial.polyroots(den)
    status="fit" if len(p)==d and np.isfinite(p).all() and np.all(p.real<0) else "unstable_or_order_loss"
    return {"status":status,"numerator":b.tolist(),"denominator":den.tolist(),
            "normalized_poles":[[float(v.real),float(v.imag)] for v in p]}


def evaluate(result,f):
    if result["status"]!="fit":raise ValueError("Impedance fit refused.")
    s=1j*np.asarray(f,dtype=float)/SCALE_HZ
    return np.polynomial.polynomial.polyval(s,result["numerator"])/np.polynomial.polynomial.polyval(s,result["denominator"])


def measure(m74,m72):
    variants={f"{rail}-{side}":injection(m74,m72,rail,side) for rail in (12,15) for side in (1,2)}
    tt=ac_responses(variants,TRAIN,probes=PROBES);hh=ac_responses(variants,HOLDOUT,probes=PROBES)
    rows=[];source=[]
    for rail in (12,15):
        for side in (1,2):
            a=np.asarray(tt[f"{rail}-{side}"]);b=np.asarray(hh[f"{rail}-{side}"])
            z=a[:,side-1];held=b[:,side-1]
            if np.any(abs(held)<1e-12):raise ValueError("Zero heldout impedance.")
            cross=float(max(np.max(abs(a[:,2-side])),np.max(abs(b[:,2-side]))))
            source.append({"rail_v":rail,"output":side,"loaded_ohm":LOADS[side-1],
                           "training_ohm":[[float(v.real),float(v.imag)] for v in z],
                           "heldout_ohm":[[float(v.real),float(v.imag)] for v in held],"max_cross_port_v":cross})
            for n,d in ORDERS:
                r=fit(TRAIN,z,n,d)
                row={"rail_v":rail,"output":side,"numerator_order":n,"denominator_order":d,"fit":r,"holdout_pass":False}
                if r["status"]=="fit":
                    error=evaluate(r,HOLDOUT)-held
                    aerr=float(np.max(abs(error)));rel=float(np.max(abs(error/held)))
                    row.update(max_absolute_error_ohm=aerr,max_relative_error=rel,
                               holdout_pass=aerr<=ABS_LIMIT_OHM and rel<=REL_LIMIT and cross<=1e-12)
                rows.append(row)
    return {"scope":"loaded_output_impedance_disjoint_frequency_fit_only","training_hz":TRAIN,
            "heldout_hz":HOLDOUT,"scale_hz":SCALE_HZ,"absolute_limit_ohm":ABS_LIMIT_OHM,
            "relative_limit":REL_LIMIT,"orders":ORDERS,"loaded_ohm":LOADS,
            "measured_AC_output_observations":len(variants)*(len(TRAIN)+len(HOLDOUT))*2,"source_observations":source,
            "results":rows,"whole_circuit_DSP_qualified":False,"original_vendor_model_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl074",type=Path,required=True);p.add_argument("--tl072",type=Path,required=True)
    a=p.parse_args();checked_source(a.directory)
    m74=translate_linear_poly(model_bytes(a.tl074,TL074_SHA));m72=translate_linear_poly(model_bytes(a.tl072,TL072_SHA))
    print(json.dumps(measure(m74,m72),indent=2,allow_nan=False))
