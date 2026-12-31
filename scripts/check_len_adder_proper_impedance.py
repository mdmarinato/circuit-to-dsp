"""Proper impedance candidates with AC holdout and load stability qualification.

The translated vendor model is observed at explicit frequencies through an
extended small-signal diagnostic (not physical HF validation). Prespecified
proper orders, relative training weighting and fixed heldout limits. A good
audio-band fit alone never permits an unstable loaded correction.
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
from scripts.check_len_adder_load_stability import load_transfer
from scripts.spice_decks import ac_responses

TRAIN=(40,160,650,2600,7800,19500,38000,80000,160000,320000,640000,1280000,2560000,5120000,10240000)
HOLDOUT=(55,300,950,4100,9300,14200,27000,39500,120000,240000,480000,960000,1920000,3840000,7680000)
SCALE_HZ=1000000
ORDERS=(1,2,3,4)
ABS_LIMIT_OHM=.001
REL_LIMIT=.001
GRID=ROOT/"database/source-revision-audits/len-adder-load-stability-216.json"


def fit(frequency,z,order):
    f=np.asarray(frequency,dtype=float);h=np.asarray(z,dtype=complex)
    if (f.ndim!=1 or h.shape!=f.shape or not np.isfinite(f).all() or np.any(f<=0)
            or not np.isfinite(h).all() or len(set(f))!=len(f) or order not in ORDERS):
        raise ValueError("Invalid proper fit population.")
    s=1j*f/SCALE_HZ
    weight=1/np.maximum(abs(h),.001)
    a=np.column_stack([*(s**i for i in range(order+1)),*(-h*s**i for i in range(1,order+1))])*weight[:,None]
    target=h*weight
    m=np.vstack((a.real,a.imag));rhs=np.r_[target.real,target.imag]
    x,_,rank,_=np.linalg.lstsq(m,rhs,rcond=None)
    if rank!=m.shape[1] or not np.isfinite(x).all():return {"status":"rank_deficient","rank":int(rank)}
    b=x[:order+1];den=np.r_[1.,x[order+1:]]
    poles=np.polynomial.polynomial.polyroots(den)
    status="fit" if len(poles)==order and np.isfinite(poles).all() and np.all(poles.real<0) else "unstable_or_order_loss"
    return {"status":status,"numerator":b.tolist(),"denominator":den.tolist(),
            "normalized_poles":[[float(v.real),float(v.imag)] for v in poles]}


def evaluate(result,f):
    if result["status"]!="fit":raise ValueError("Proper impedance fit refused.")
    s=1j*np.asarray(f,dtype=float)/SCALE_HZ
    return np.polynomial.polynomial.polyval(s,result["numerator"])/np.polynomial.polynomial.polyval(s,result["denominator"])


def measure(m74,m72):
    grid=json.loads(GRID.read_text())["load_grid"]
    variants={f"{rail}-{side}":injection(m74,m72,rail,side) for rail in (12,15) for side in (1,2)}
    t=ac_responses(variants,TRAIN,probes=PROBES);h=ac_responses(variants,HOLDOUT,probes=PROBES)
    rows=[];source=[]
    for rail in (12,15):
        for side in (1,2):
            a=np.asarray(t[f"{rail}-{side}"]);b=np.asarray(h[f"{rail}-{side}"])
            z=a[:,side-1];held=b[:,side-1]
            cross=float(max(np.max(abs(a[:,2-side])),np.max(abs(b[:,2-side]))))
            if np.any(abs(held)<1e-12):raise ValueError("Zero heldout impedance.")
            source.append({"rail_v":rail,"output":side,"training_ohm":[[float(v.real),float(v.imag)] for v in z],
                           "heldout_ohm":[[float(v.real),float(v.imag)] for v in held],"max_cross_port_v":cross})
            for order in ORDERS:
                r=fit(TRAIN,z,order)
                row={"rail_v":rail,"output":side,"order":order,"fit":r,"holdout_pass":False,"all_loads_stable":False}
                if r["status"]=="fit":
                    error=evaluate(r,HOLDOUT)-held
                    abs_err=float(np.max(abs(error)));rel=float(np.max(abs(error/held)))
                    aerr=float(np.max(abs(error[np.asarray(HOLDOUT)<=40000])))
                    verdict=abs_err<=ABS_LIMIT_OHM and rel<=REL_LIMIT and cross<=1e-12
                    stability=[]
                    for load in grid[str(side)]:
                        c=load_transfer(r,LOADS[side-1],load)
                        stability.append({"load_ohm":load,"status":c["status"],"normalized_poles":c.get("normalized_poles",[])})
                    row.update(max_absolute_error_ohm=abs_err,max_relative_error=rel,max_audio_error_ohm=aerr,
                               holdout_pass=verdict,load_stability=stability,
                               all_loads_stable=all(v["status"] in ("stable","identity") for v in stability))
                row["qualified_for_discrete_study"]=row["holdout_pass"] and row["all_loads_stable"]
                rows.append(row)
    return {"scope":"proper_impedance_extended_translated_AC_and_load_stability_only","training_hz":TRAIN,
            "heldout_hz":HOLDOUT,"scale_hz":SCALE_HZ,"orders":ORDERS,
            "absolute_limit_ohm":ABS_LIMIT_OHM,"relative_limit":REL_LIMIT,"load_grid":grid,
            "measured_AC_outputs":len(variants)*(len(TRAIN)+len(HOLDOUT))*2,"source_observations":source,
            "results":rows,"whole_circuit_DSP_qualified":False,"original_vendor_model_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl074",type=Path,required=True);p.add_argument("--tl072",type=Path,required=True)
    a=p.parse_args();checked_source(a.directory)
    m74=translate_linear_poly(model_bytes(a.tl074,TL074_SHA));m72=translate_linear_poly(model_bytes(a.tl072,TL072_SHA))
    print(json.dumps(measure(m74,m72),indent=2,allow_nan=False))
