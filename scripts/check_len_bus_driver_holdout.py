"""Freeze both passing orders and validate every fixed input/switch state.

New frequencies disjoint from the fit and prior holdout; no refit. Separate
internal bus-buffer outputs from the externally isolated bus terminals.
"""
import argparse
import itertools
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_bus_driver_fit import (TRAIN,HOLDOUT,LIMITS,IDLE_LIMIT,OUT_PROBES,evaluate,vendor_deck,source_review,audit,
                                               model_bytes,TL074_SHA,translate_linear_poly,ac_responses,SOURCE_OHMS)
from scripts.check_len_bus_driver_ideal import STATES

FREQS=(110,460,975,2600,6800,14250,25750,36600)
FIT=ROOT/"database/source-revision-audits/len-bus-driver-fit-248.json"
ORDERS=((0,1),(1,2))


def qualified_fits():
    r=json.loads(FIT.read_text())
    if set(FREQS)&(set(r["training_hz"])|set(r["holdout_hz"])):raise ValueError("Fit holdout is not independent.")
    selected={(v["rail_v"],v["switch_closed"],v["driver"],v["source_ohm"],v["port"],tuple(v["order"])):v["fit"]
              for v in r["results"] if tuple(v["order"]) in ORDERS and v["holdout_pass"]}
    if len(selected)!=64:raise ValueError("Require exact complete qualified basis population.")
    return selected


def predict(fits,rail,mask,closed,driver,rs,order,freqs):
    y=np.zeros((len(freqs),6),complex)
    if mask[driver]:
        for j,port in enumerate(OUT_PROBES[:4]):
            if driver==j//2:y[:,j]=evaluate(fits[(rail,closed,driver,rs,port,order)],freqs)
    if closed:y[:,4]=y[:,1];y[:,5]=y[:,3]
    return y


def measure(directory,model_path):
    audit(source_review(directory)["ledger"]);fits=qualified_fits()
    model=translate_linear_poly(model_bytes(model_path,TL074_SHA))
    cases=list(itertools.product((12,15),STATES,(False,True),(0,1),SOURCE_OHMS))
    actual=ac_responses({str(i):vendor_deck(model,mask,closed,driver,rs,rail)
                        for i,(rail,mask,closed,driver,rs) in enumerate(cases)},FREQS,probes=OUT_PROBES)
    rows=[]
    for i,(rail,mask,closed,driver,rs) in enumerate(cases):
        real=np.asarray(actual[str(i)])
        for order in ORDERS:
            pred=predict(fits,rail,mask,closed,driver,rs,order,FREQS)
            for j,port in enumerate(OUT_PROBES):
                y=pred[:,j];r=real[:,j]
                row={"rail_v":rail,"jack_patched":mask,"switch_closed":closed,"driver":driver,
                     "source_ohm":rs,"port":port,"order":order,"active":bool(np.max(abs(y))>IDLE_LIMIT),
                     "max_complex_error_v":float(np.max(abs(y-r)))}
                if row["active"] and np.min(abs(r))>1e-15:
                    ratio=y/r;g=float(np.max(abs(20*np.log10(abs(ratio)))));ph=float(np.max(abs(np.angle(ratio,deg=True))))
                    row.update(max_gain_error_db=g,max_phase_error_deg=ph,pass_holdout=g<=LIMITS[0] and ph<=LIMITS[1])
                elif not row["active"]:
                    idle=float(max(np.max(abs(r)),np.max(abs(y))));row.update(max_idle_v=idle,pass_holdout=idle<=IDLE_LIMIT)
                else:row.update(reason="Near-zero actual active response",pass_holdout=False)
                rows.append(row)
    return {"scope":"bus_driver_frozen_two_order_all_fixed_mask_holdout","frequency_hz":FREQS,"fit_orders":ORDERS,
            "limits_db_deg":LIMITS,"idle_limit_v":IDLE_LIMIT,"basis_cases":len(cases),
            "AC_output_observations":len(cases)*len(FREQS)*len(OUT_PROBES),"results":rows,"refitted":False,
            "whole_circuit_DSP_qualified":False,"actual_vendor_model_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl074",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074),separators=(",",":"),allow_nan=False))
