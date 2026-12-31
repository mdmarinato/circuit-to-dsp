"""Fit the exact-source translated Adder signal reference; preserve all refusals.

No LED/power/package interaction, original vendor execution, DSP or physical
qualification is established. The two model orders and frequency grids are
fixed; no fitting on holdouts.
"""
import argparse
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_adder_signal_reference import checked_source,model_bytes,TL072_SHA,TL074_SHA,deck,PROBES,LOADS
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.spice_decks import ac_responses

TRAIN=(20,100,400,1600,6400,16000,40000)
HOLDOUT=(125,500,1000,2000,5000,10000,20000,30000)
SCALE_HZ=40000
ORDERS=((0,1),(2,3))
LIMITS=(.001,.05)


def fit(frequencies,response,numerator_order,denominator_order):
    """Real least-squares rational fit in normalized s=j*f/SCALE_HZ."""
    f=np.asarray(frequencies,dtype=float)
    h=np.asarray(response,dtype=complex)
    if (f.ndim!=1 or h.shape!=f.shape or not np.isfinite(f).all()
            or not np.isfinite(h).all() or np.any(f<=0) or np.any(abs(h)<1e-12)
            or len(set(f))!=len(f) or (numerator_order,denominator_order) not in ORDERS):
        raise ValueError("Invalid fit population.")
    s=1j*f/SCALE_HZ
    a=np.column_stack([*(s**i for i in range(numerator_order+1)),
                       *(-h*s**i for i in range(1,denominator_order+1))])
    m=np.vstack((a.real,a.imag)); target=np.concatenate((h.real,h.imag))
    x,_,rank,_=np.linalg.lstsq(m,target,rcond=None)
    if rank!=m.shape[1] or not np.isfinite(x).all():
        return {"status":"rank_deficient","rank":int(rank)}
    numerator=x[:numerator_order+1]
    denominator=np.r_[1.,x[numerator_order+1:]]
    poles=np.polynomial.polynomial.polyroots(denominator)
    status="fit" if (len(poles)==denominator_order and np.isfinite(poles).all()
                      and np.all(poles.real<0)) else "unstable_or_order_loss"
    return {"status":status,"numerator":numerator.tolist(),"denominator":denominator.tolist(),
            "normalized_poles":[[float(p.real),float(p.imag)] for p in poles]}


def evaluate(result,frequencies):
    if result["status"]!="fit":raise ValueError("Refused fit.")
    s=1j*np.asarray(frequencies)/SCALE_HZ
    return np.polynomial.polynomial.polyval(s,result["numerator"])/np.polynomial.polynomial.polyval(s,result["denominator"])


def measure(m74,m72):
    variants={f"{rail}-{driver}":deck(m74,m72,(True,)*6,driver,rail)
              for rail in (12,15) for driver in range(1,7)}
    t=ac_responses(variants,TRAIN,probes=PROBES)
    h=ac_responses(variants,HOLDOUT,probes=PROBES)
    rows=[]
    idle=[]
    for rail in (12,15):
        for driver in range(1,7):
            key=f"{rail}-{driver}"; side=(driver-1)//3
            training=np.asarray(t[key]); held=np.asarray(h[key])
            idle.append(float(max(np.max(abs(training[:,1-side])),np.max(abs(held[:,1-side])))))
            for a,b in ORDERS:
                result=fit(TRAIN,training[:,side],a,b)
                row={"rail_v":rail,"driver":driver,"output":side+1,
                     "numerator_order":a,"denominator_order":b,"fit":result,"holdout_pass":False}
                if result["status"]=="fit":
                    predicted=evaluate(result,HOLDOUT)
                    err=predicted/held[:,side]
                    gain=float(np.max(abs(20*np.log10(abs(err)))))
                    phase=float(np.max(abs(np.angle(err,deg=True))))
                    row.update(max_holdout_gain_error_db=gain,max_holdout_phase_error_deg=phase,
                               holdout_pass=gain<=LIMITS[0] and phase<=LIMITS[1])
                rows.append(row)
    return {"scope":"translated_vendor_adder_analog_fit_only",
            "training_hz":TRAIN,"heldout_hz":HOLDOUT,"scale_hz":SCALE_HZ,"fixed_limits_db_deg":LIMITS,
            "nominal_rails_v":[12,15],"output_loads_ohm":LOADS,"external_source_ohm":1000,
            "active_input_masks":"all_six_plugged_only","measured_AC_outputs":len(variants)*(len(TRAIN)+len(HOLDOUT))*2,
            "max_idle_cross_output_v":max(idle),"results":rows,"total":len(rows),
            "passed":sum(r["holdout_pass"] for r in rows),"whole_circuit_DSP_qualified":False,
            "original_vendor_model_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl074",type=Path,required=True)
    p.add_argument("--tl072",type=Path,required=True)
    a=p.parse_args();checked_source(a.directory)
    m74=translate_linear_poly(model_bytes(a.tl074,TL074_SHA));m72=translate_linear_poly(model_bytes(a.tl072,TL072_SHA))
    print(json.dumps(measure(m74,m72),indent=2,allow_nan=False))
