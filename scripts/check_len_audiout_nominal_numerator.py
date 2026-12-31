"""Separate stable-denominator nominal digital numerator trials for balanced paths."""
import argparse
import itertools
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_audiout_coherent_fit import candidates,expand,FIXTURES,FRACTIONS,LOADS,loaded,vendor_deck,source_review,model_bytes,TL072_SHA,TL074_SHA,translate_linear_poly
from scripts.check_len_audiout_line_fit import TRAIN,HOLDOUT,PORTS
from scripts.check_len_mixer2_nominal_numerator import proxy,evaluate,compare
from scripts.check_len_mixer2_signal_fit import LIMITS,SCALE_HZ
from scripts.spice_decks import ac_responses

FIT=ROOT/"database/source-revision-audits/len-audiout-line-fit-288.json"
RATES=(48000,384000)
INDEPENDENT=(70,310,910,2260,5810,11700,17770,20000)
PROBES=("lpos","lneg","rpos","rneg")


def candidate(f,h,den,rate,order):
    a=np.asarray(den,float);z=np.polynomial.polynomial.polyroots(a)
    if rate not in RATES or len(a) not in (5,6) or order not in (len(a)-2,len(a)-1) or a[0]!=1 or len(z)!=len(a)-1 or not np.isfinite(z).all() or np.any(z.real>=0):
        raise ValueError("Frozen stable reviewed denominator required.")
    t=proxy(f,rate);m=np.column_stack([t**k for k in range(order+1)])
    data=np.asarray(h)*np.polynomial.polynomial.polyval(t,a)
    # Fit only numerator. Normalize equation residual by the actual complex
    # target denominator product magnitude, avoiding domination by high-frequency powers.
    norm=np.maximum(abs(data),np.max(abs(data))*1e-12)
    m=m/norm[:,None];data=data/norm
    b,_,rank,_=np.linalg.lstsq(np.vstack((m.real,m.imag)),np.r_[data.real,data.imag],rcond=None)
    if rank!=order+1 or not np.isfinite(b).all():return {"status":"rank_deficient","rank":int(rank)}
    return {"status":"fit","numerator":b.tolist(),"denominator":a.tolist(),"digital_proxy":True,"denominator_changed":False}


def measure(directory,path72,path74):
    if source_review(directory)["coverage"]["observed_contact_count"]!=199:raise ValueError("Source ledger differs.")
    if set(INDEPENDENT)&(set(TRAIN)|set(HOLDOUT)):raise ValueError("Independent grid overlaps.")
    frozen=candidates();report=json.loads(FIT.read_text())
    ti=[i for i,f in enumerate(TRAIN) if f<=20000];hi=[i for i,f in enumerate(HOLDOUT) if f<=20000]
    tf=np.asarray(TRAIN)[ti];hf=np.asarray(HOLDOUT)[hi]
    m72=translate_linear_poly(model_bytes(path72,TL072_SHA));m74=translate_linear_poly(model_bytes(path74,TL074_SHA))
    cases=list(itertools.product(FRACTIONS,range(2),(12,15),FIXTURES))
    ref=ac_responses({str(i):loaded(vendor_deck(m72,m74,(True,True),q,drv,LOADS[0],rail),fix)
                      for i,(q,drv,rail,fix) in enumerate(cases)},INDEPENDENT,probes=PROBES)
    index={v:i for i,v in enumerate(cases)}
    rows=[]
    for rate in RATES:
        for row in report["source"]:
            port=row["port"]
            if port not in ("differential","common"):continue
            q=tuple(row["pot_resistance_fractions"]);drv=row["driver"];rail=row["rail_v"];fix=tuple(row["load_fixture_ohm"]);side=row["side"]
            fit=frozen[(q,drv,rail,fix,side,port)];den=fit["denominator"]
            target=expand(np.asarray(ref[str(index[q,drv,rail,fix])]))[drv][:,PORTS.index(port)]
            tr=np.asarray([complex(*v) for v in row["training_AC_v"]])[ti];ho=np.asarray([complex(*v) for v in row["holdout_AC_v"]])[hi]
            for order in (len(den)-2,len(den)-1):
                f=candidate(tf,tr,den,rate,order)
                rows.append({"rate":rate,"pot_resistance_fractions":q,"driver":drv,"rail_v":rail,"load_fixture_ohm":fix,
                             "side":side,"port":port,"numerator_order":order,"fit":f,
                             "holdout":compare(f,hf,ho,rate),"independent":compare(f,INDEPENDENT,target,rate)})
    return {"scope":"separate_balanced_stable_denominator_nominal_proxy_only",
            "rates":RATES,"training_hz":tf.tolist(),"holdout_hz":hf.tolist(),"independent_hz":INDEPENDENT,
            "actual_independent_terminal_AC_observations":len(cases)*len(INDEPENDENT)*len(PROBES),"limits_db_deg":LIMITS,
            "results":rows,"denominator_changed":False,"compiled_host_qualified":False,
            "actual_lm4808_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl072",type=Path,required=True);p.add_argument("--tl074",type=Path,required=True)
    a=p.parse_args();print(json.dumps(measure(a.directory,a.tl072,a.tl074),separators=(",",":"),allow_nan=False))
