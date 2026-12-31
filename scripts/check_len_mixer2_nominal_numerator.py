"""Separate stable-pole digital nominal compensation, not analog equivalence.

Keep the denominator of the frozen 3/4 analog transfer fixed in the
bilinear proxy. Fit only real numerator coefficients against actual nominal
training response. Equal-degree candidate has direct feedthrough; never
reinterpret it as the original analog circuit or promote without host checks.
"""
import argparse
import itertools
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_mixer2_fit_holdout import qualified_fits
from scripts.check_len_mixer2_signal_fit import TRAIN,HOLDOUT,SCALE_HZ,LIMITS
from scripts.check_len_mixer2_vendor_open import vendor_deck,source_review,model_bytes,TL074_SHA,translate_linear_poly,ac_responses,FRACTIONS

SOURCE=ROOT/"database/source-revision-audits/len-mixer2-signal-fit-265.json"
RATES=(48000,384000)
ORDERS=(3,4)
INDEPENDENT=(75,315,910,2300,6200,14300,20000)


def proxy(f,rate):
    return 1j*rate/(np.pi*SCALE_HZ)*np.tan(np.pi*np.asarray(f)/rate)


def candidate(f,h,den,rate,order):
    if rate not in RATES or order not in ORDERS:raise ValueError("Unreviewed digital candidate.")
    a=np.asarray(den,float);z=np.polynomial.polynomial.polyroots(a)
    if len(a)!=5 or a[0]!=1 or len(z)!=4 or not np.isfinite(z).all() or np.any(z.real>=0):raise ValueError("Frozen stable denominator required.")
    t=proxy(f,rate);m=np.column_stack([t**k for k in range(order+1)])
    data=np.asarray(h)*np.polynomial.polynomial.polyval(t,a)
    b,_,rank,_=np.linalg.lstsq(np.vstack((m.real,m.imag)),np.r_[data.real,data.imag],rcond=None)
    if rank!=order+1 or not np.isfinite(b).all():return {"status":"rank_deficient","rank":int(rank)}
    return {"status":"fit","numerator":b.tolist(),"denominator":a.tolist(),"digital_proxy":True,"denominator_changed":False}


def evaluate(fit,f,rate):
    if fit["status"]!="fit":raise ValueError("Refused candidate.")
    z=proxy(f,rate)
    return np.polynomial.polynomial.polyval(z,fit["numerator"])/np.polynomial.polynomial.polyval(z,fit["denominator"])


def compare(fit,f,ref,rate):
    if fit["status"]!="fit":return {"pass":False,"reason":fit["status"]}
    p=evaluate(fit,f,rate)
    if min(np.min(abs(p)),np.min(abs(ref)))<=1e-15:return {"pass":False,"reason":"Near-zero ratio."}
    z=p/ref;g=float(np.max(abs(20*np.log10(abs(z)))));ph=float(np.max(abs(np.angle(z,deg=True))))
    return {"pass":g<=LIMITS[0] and ph<=LIMITS[1],"max_db":g,"max_deg":ph}


def measure(directory,model_path):
    if source_review(directory)["coverage"]["observed_contact_count"]!=226:raise ValueError("Source ledger differs.")
    frozen=qualified_fits();r=json.loads(SOURCE.read_text())
    ti=[i for i,f in enumerate(TRAIN) if f<=20000];hi=[i for i,f in enumerate(HOLDOUT) if f<=20000]
    tf=np.asarray(TRAIN)[ti];hf=np.asarray(HOLDOUT)[hi]
    if set(INDEPENDENT)&(set(TRAIN)|set(HOLDOUT)):raise ValueError("Independent nominal grid overlaps.")
    model=translate_linear_poly(model_bytes(model_path,TL074_SHA))
    cases=list(itertools.product((12,15),FRACTIONS,(False,True),range(6)))
    ref=ac_responses({str(i):vendor_deck(model,(True,)*6,patched,q,drv,rail)
                       for i,(rail,q,patched,drv) in enumerate(cases)},INDEPENDENT,probes=("out1","out2"))
    index={v:i for i,v in enumerate(cases)}
    rows=[]
    for rate in RATES:
        for source in r["source"]:
            rail=source["rail_v"];q=tuple(source["pot_resistance_fractions"]);patched=source["output1_patched"];drv=source["driver"];port=source["port"]
            target=np.asarray(ref[str(index[rail,q,patched,drv])])[:,int(port[-1])-1]
            tr=np.asarray([complex(*v) for v in source["training_AC_v"]])[ti];ho=np.asarray([complex(*v) for v in source["holdout_AC_v"]])[hi]
            den=frozen[rail,q,patched,drv,port]["denominator"]
            for order in ORDERS:
                fit=candidate(tf,tr,den,rate,order)
                rows.append({"rate":rate,"rail_v":rail,"pot_resistance_fractions":q,"output1_patched":patched,"driver":drv,
                             "port":port,"route":source["route"],"numerator_order":order,"fit":fit,
                             "holdout":compare(fit,hf,ho,rate),"independent":compare(fit,INDEPENDENT,target,rate)})
    return {"scope":"open_detector_stable_frozen_denominator_nominal_band_digital_proxy_only","rates":RATES,
            "numerator_orders":ORDERS,"fixed_denominator_order":4,"training_hz":tf.tolist(),"holdout_hz":hf.tolist(),
            "independent_hz":INDEPENDENT,"actual_independent_AC_observations":len(cases)*len(INDEPENDENT)*2,
            "limits_db_deg":LIMITS,"results":rows,"compiled_host_qualified":False,"actual_detector_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl074",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074),separators=(",",":"),allow_nan=False))
