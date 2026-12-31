"""Disjoint finite translated-output rational fit for a fixed bounded profile family."""
import argparse,itertools,json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_filter2_finite_signal import finite_deck
from scripts.check_len_filter2_switch import measure as switch_review
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.spice_decks import ac_responses
TRAIN=(20,35,60,110,190,330,560,900,1500,2300,3400,4900,6800,9000,11900,14500,17500,20000)
HOLDOUT=(27,48,83,150,260,440,750,1200,1900,2850,4100,5800,7800,10300,13200,16100,19200)
ORDERS=((2,3),(3,4),(4,5),(5,6),(6,7),(7,8))
SCALE_HZ=2000
LIMITS=(.001,.05)
CASES=tuple(itertools.product((1,2),("hp","bp","lp"),(.2,.8),(.2,.8)))
GAIN=.25
SOURCE=1000
LOAD=100000
RAIL=12

def fit(freq,response,n,d):
    f=np.asarray(freq,dtype=float);h=np.asarray(response,dtype=complex)
    if f.shape!=h.shape or f.ndim!=1 or not np.isfinite(f).all() or not np.isfinite(h).all() or np.any(f<=0) or min(abs(h))<1e-12 or len(set(f))!=len(f) or (n,d) not in ORDERS:
        raise ValueError("Invalid fixed training population.")
    s=1j*f/SCALE_HZ
    a=np.column_stack([*(s**k for k in range(n+1)),*(-h*s**k for k in range(1,d+1))])
    weights=1/abs(h)
    a=a*weights[:,None];rhs=h*weights
    m=np.vstack((a.real,a.imag));y=np.r_[rhs.real,rhs.imag]
    # Positive column normalization determined only from the training matrix.
    scale=np.linalg.norm(m,axis=0)
    if np.any(scale==0) or not np.isfinite(scale).all():return {"status":"rank_deficient"}
    x,_,rank,_=np.linalg.lstsq(m/scale,y,rcond=None)
    if rank!=m.shape[1] or not np.isfinite(x).all():return {"status":"rank_deficient","rank":int(rank)}
    x=x/scale;num=x[:n+1];den=np.r_[1.,x[n+1:]]
    poles=np.polynomial.polynomial.polyroots(den)
    status="fit" if len(poles)==d and np.isfinite(poles).all() and np.all(poles.real<0) else "unstable_or_order_loss"
    return {"status":status,"numerator":num.tolist(),"denominator":den.tolist(),
            "normalized_poles":[[float(z.real),float(z.imag)] for z in poles]}

def evaluate(r,freq):
    if r["status"]!="fit":raise ValueError("Refused fit.")
    s=1j*np.asarray(freq,dtype=float)/SCALE_HZ
    return np.polynomial.polynomial.polyval(s,r["numerator"])/np.polynomial.polynomial.polyval(s,r["denominator"])

def measure(directory,model_path):
    if set(TRAIN)&set(HOLDOUT):raise ValueError("Independent holdout overlaps training.")
    source=switch_review(directory)
    if source["actual_bridge_copper_continuity_qualified"] is not False:raise ValueError("Original board scope differs.")
    model=translate_linear_poly(model_bytes(model_path,TL074_SHA))
    decks={str(i):finite_deck(model,m,f,q,GAIN,SOURCE,LOAD,RAIL) for i,(_,m,f,q) in enumerate(CASES)}
    # The two grids are independently executed, no holdout refit.
    tr=ac_responses(decks,TRAIN,probes=("out",));ho=ac_responses(decks,HOLDOUT,probes=("out",))
    rows=[];sources=[]
    for i,(channel,mode,f,q) in enumerate(CASES):
        context={"channel":channel,"mode":mode,"frequency_resistance_fraction":f,"Q_resistance_fraction":q}
        a=np.asarray(tr[str(i)])[:,0];b=np.asarray(ho[str(i)])[:,0]
        sources.append({**context,"training_AC_v":[[float(z.real),float(z.imag)] for z in a],"holdout_AC_v":[[float(z.real),float(z.imag)] for z in b]})
        for n,d in ORDERS:
            r=fit(TRAIN,a,n,d);row={**context,"order":[n,d],"fit":r,"holdout_pass":False}
            if r["status"]=="fit":
                ratio=evaluate(r,HOLDOUT)/b
                db=float(np.max(abs(20*np.log10(abs(ratio)))));deg=float(np.max(abs(np.angle(ratio,deg=True))))
                row.update(max_db=db,max_deg=deg,holdout_pass=db<=LIMITS[0] and deg<=LIMITS[1])
            rows.append(row)
    return {"scope":"actual_translated_Filter2_fixed_output_rational_fit_disjoint_holdout_only","training_hz":TRAIN,"holdout_hz":HOLDOUT,
        "orders":ORDERS,"scale_hz":SCALE_HZ,"limits_db_deg":LIMITS,"rail_v":RAIL,"gain_resistance_fraction":GAIN,"source_ohm":SOURCE,"load_ohm":LOAD,
        "sources":sources,"rows":rows,"original_vendor_model_qualified":False,"actual_switch_bridge_qualified":False,
        "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);p.add_argument("--tl074",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074),separators=(",",":"),allow_nan=False))
