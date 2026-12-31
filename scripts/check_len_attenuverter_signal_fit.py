"""Fixed-order fit of the translated TL074 signal reference, no holdout refit.

Use both inputs explicitly patched while asking both output-normal states.
Every direct/cross basis is independent; retain unstable/deficient and
holdout-failing candidates. This is not the original vendor model, a DSP
export, actual reference behavior or hardware.
"""
import argparse
import itertools
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_attenuverter_ideal_signal import source_review,audit,FRACTIONS
from scripts.check_len_attenuverter_vendor_signal import vendor_deck
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.spice_decks import ac_responses

TRAIN=(30,180,700,1500,3500,9000,18000,28000,38000)
HOLDOUT=(75,300,1200,4000,11000,22000,33000,40000)
SCALE_HZ=40000
ORDERS=((0,1),(1,2),(2,3),(3,4))
LIMITS=(.001,.05)


def fit(frequency,response,n,d):
    f=np.asarray(frequency,dtype=float);h=np.asarray(response,dtype=complex)
    if (f.ndim!=1 or h.shape!=f.shape or not np.isfinite(f).all() or np.any(f<=0)
        or not np.isfinite(h).all() or np.any(abs(h)<1e-12) or len(set(f))!=len(f) or (n,d) not in ORDERS):
        raise ValueError("Invalid signal fit population.")
    s=1j*f/SCALE_HZ
    a=np.column_stack([*(s**i for i in range(n+1)),*(-h*s**i for i in range(1,d+1))])
    m=np.vstack((a.real,a.imag));rhs=np.r_[h.real,h.imag]
    x,_,rank,_=np.linalg.lstsq(m,rhs,rcond=None)
    if rank!=m.shape[1] or not np.isfinite(x).all():
        return {"status":"rank_deficient","rank":int(rank)}
    num=x[:n+1];den=np.r_[1.,x[n+1:]]
    p=np.polynomial.polynomial.polyroots(den)
    status="fit" if len(p)==d and np.isfinite(p).all() and np.all(p.real<0) else "unstable_or_order_loss"
    return {"status":status,"numerator":num.tolist(),"denominator":den.tolist(),
            "normalized_poles":[[float(v.real),float(v.imag)] for v in p]}


def evaluate(result,frequency):
    if result["status"]!="fit":raise ValueError("Signal fit refused.")
    s=1j*np.asarray(frequency,dtype=float)/SCALE_HZ
    return np.polynomial.polynomial.polyval(s,result["numerator"])/np.polynomial.polynomial.polyval(s,result["denominator"])


def measure(directory,model_path):
    audit(source_review(directory)["ledger"])
    model=translate_linear_poly(model_bytes(model_path,TL074_SHA))
    cases=[];decks={}
    for rail,fractions,j2,driver in itertools.product((12,15),FRACTIONS,(False,True),(1,2)):
        key=f"{rail}-{fractions[0]}-{int(j2)}-{driver}"
        decks[key]=vendor_deck(model,(True,True,j2),fractions,driver,rail);cases.append((key,rail,fractions,j2,driver))
    tr=ac_responses(decks,TRAIN,probes=("out1","out2"));ho=ac_responses(decks,HOLDOUT,probes=("out1","out2"))
    rows=[];source=[];idle=[]
    for key,rail,fractions,j2,driver in cases:
        t=np.asarray(tr[key]);h=np.asarray(ho[key])
        for side in (0,1):
            active=(driver==side+1 or (driver==1 and side==1 and not j2))
            if not active:
                idle.append({"rail_v":rail,"gain_fraction":fractions,"jack2_patched":j2,"driver":driver,"output":side+1,
                             "max_idle_v":float(max(np.max(abs(t[:,side])),np.max(abs(h[:,side]))))})
                continue
            ti=t[:,side];hi=h[:,side]
            source.append({"rail_v":rail,"gain_fraction":fractions,"jack2_patched":j2,"driver":driver,"output":side+1,
                           "training_AC_v":[[float(v.real),float(v.imag)] for v in ti],
                           "holdout_AC_v":[[float(v.real),float(v.imag)] for v in hi]})
            for n,d in ORDERS:
                f=fit(TRAIN,ti,n,d)
                row={"rail_v":rail,"gain_fraction":fractions,"jack2_patched":j2,"driver":driver,"output":side+1,
                     "numerator_order":n,"denominator_order":d,"fit":f,"holdout_pass":False}
                if f["status"]=="fit":
                    ratio=evaluate(f,HOLDOUT)/hi
                    g=float(np.max(abs(20*np.log10(abs(ratio)))));p=float(np.max(abs(np.angle(ratio,deg=True))))
                    row.update(max_gain_error_db=g,max_phase_error_deg=p,holdout_pass=g<=LIMITS[0] and p<=LIMITS[1])
                rows.append(row)
    return {"scope":"translated_TL074_attenuverter_disjoint_signal_fit_only","training_hz":TRAIN,"holdout_hz":HOLDOUT,
            "scale_hz":SCALE_HZ,"orders":ORDERS,"limits_db_deg":LIMITS,
            "basis_cases":len(cases),"AC_output_observations":len(cases)*(len(TRAIN)+len(HOLDOUT))*2,
            "source":source,"idle":idle,"results":rows,"whole_circuit_DSP_qualified":False,
            "original_vendor_model_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl074",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074),indent=2,allow_nan=False))
