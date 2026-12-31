"""Disjoint normalized proper fits of measured Mixer2 open-detector outputs.

Select active paths from training magnitude, including measured reverse
normal coupling. Retain low-amplitude, unstable, rank and holdout refusals.
Never replace the explicit open-detector boundary or infer physical fidelity.
"""
import argparse
import itertools
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_mixer2_vendor_open import vendor_deck,source_review,model_bytes,TL074_SHA,translate_linear_poly,ac_responses,FRACTIONS,LIMITS,IDLE_LIMIT

TRAIN=(25,100,375,800,1600,3600,7000,10000,15000,22000,28000,34000,39000)
HOLDOUT=(50,150,550,1200,2500,5000,12000,19000,30000,40000)
SCALE_HZ=40000
ORDERS=((0,1),(1,2),(2,3),(3,4),(4,5),(5,6))
PORTS=("out1","out2")


def fit(frequency,response,n,d):
    f=np.asarray(frequency,dtype=float);h=np.asarray(response,dtype=complex)
    if (f.ndim!=1 or f.shape!=h.shape or np.any(f<=0) or not np.isfinite(f).all()
            or not np.isfinite(h).all() or len(set(f))!=len(f) or (n,d) not in ORDERS):raise ValueError("Invalid fit population.")
    scale=float(np.max(abs(h)))
    if scale<=IDLE_LIMIT:return {"status":"inactive_training"}
    s=1j*f/SCALE_HZ;normalized=h/scale
    a=np.column_stack([*(s**i for i in range(n+1)),*(-normalized*s**i for i in range(1,d+1))])
    m=np.vstack((a.real,a.imag));rhs=np.r_[normalized.real,normalized.imag]
    x,_,rank,_=np.linalg.lstsq(m,rhs,rcond=None)
    if rank!=m.shape[1] or not np.isfinite(x).all():return {"status":"rank_deficient","rank":int(rank),"training_scale_v":scale}
    num=x[:n+1]*scale;den=np.r_[1.,x[n+1:]]
    poles=np.polynomial.polynomial.polyroots(den)
    stable=len(poles)==d and np.isfinite(poles).all() and np.all(poles.real<0)
    return {"status":"fit" if stable else "unstable_or_order_loss","training_scale_v":scale,"numerator":num.tolist(),
            "denominator":den.tolist(),"normalized_poles":[[float(v.real),float(v.imag)] for v in poles]}


def evaluate(result,frequency):
    if result["status"]!="fit":raise ValueError("Refused fit.")
    s=1j*np.asarray(frequency,dtype=float)/SCALE_HZ
    return np.polynomial.polynomial.polyval(s,result["numerator"])/np.polynomial.polynomial.polyval(s,result["denominator"])


def measure(directory,model_path):
    if source_review(directory)["coverage"]["observed_contact_count"]!=226:raise ValueError("Source ledger differs.")
    model=translate_linear_poly(model_bytes(model_path,TL074_SHA))
    cases=list(itertools.product((12,15),FRACTIONS,(False,True),range(6)))
    decks={str(i):vendor_deck(model,(True,)*6,patched,q,drv,rail) for i,(rail,q,patched,drv) in enumerate(cases)}
    tr=ac_responses(decks,TRAIN,probes=PORTS);ho=ac_responses(decks,HOLDOUT,probes=PORTS)
    rows=[];sources=[];idle=[]
    for i,(rail,q,patched,driver) in enumerate(cases):
        t=np.asarray(tr[str(i)]);h=np.asarray(ho[str(i)])
        for j,port in enumerate(PORTS):
            train=t[:,j];hold=h[:,j]
            route="direct" if driver//3==j else ("normal_forward" if driver<3 else "normal_reverse")
            common={"rail_v":rail,"pot_resistance_fractions":q,"output1_patched":patched,"driver":driver,"port":port,"route":route}
            if np.max(abs(train))<=IDLE_LIMIT:
                max_idle=float(max(np.max(abs(train)),np.max(abs(hold))))
                idle.append({**common,"max_idle_v":max_idle,"pass":max_idle<=IDLE_LIMIT});continue
            sources.append({**common,"training_AC_v":[[float(v.real),float(v.imag)] for v in train],
                            "holdout_AC_v":[[float(v.real),float(v.imag)] for v in hold]})
            for order in ORDERS:
                f=fit(TRAIN,train,*order)
                row={**common,"order":order,"fit":f,"holdout_pass":False}
                if f["status"]=="fit":
                    p=evaluate(f,HOLDOUT)
                    row["max_complex_error_v"]=float(np.max(abs(p-hold)))
                    if np.min(abs(hold))>1e-15 and np.min(abs(p))>1e-15:
                        ratio=p/hold;g=float(np.max(abs(20*np.log10(abs(ratio)))));ph=float(np.max(abs(np.angle(ratio,deg=True))))
                        row.update(max_gain_error_db=g,max_phase_error_deg=ph,holdout_pass=g<=LIMITS[0] and ph<=LIMITS[1])
                    else:row["reason"]="Near-zero held-out path."
                rows.append(row)
    return {"scope":"translated_TL074_mixer2_open_detector_disjoint_output_fit_only","training_hz":TRAIN,"holdout_hz":HOLDOUT,
            "scale_hz":SCALE_HZ,"orders":ORDERS,"limits_db_deg":LIMITS,"idle_limit_v":IDLE_LIMIT,
            "basis_cases":len(cases),"AC_output_observations":len(cases)*(len(TRAIN)+len(HOLDOUT))*len(PORTS),
            "source":sources,"idle":idle,"results":rows,"refitted":False,"actual_detector_qualified":False,
            "actual_vendor_model_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl074",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074),separators=(",",":"),allow_nan=False))
