"""Disjoint rational fit of translated Bus Driver signal branches.

Fit four buffered outputs only with both inputs patched; the bus-terminal
relationship is measured separately and is never replaced by a mono model.
Preserve all refused orders; no holdout refit or original vendor claim.
"""
import argparse
import itertools
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_bus_driver_vendor import vendor_deck,source_review,audit,model_bytes,TL074_SHA,translate_linear_poly,ac_responses,OUT_PROBES,IDLE_LIMIT
from scripts.check_len_bus_driver_ideal import SOURCE_OHMS
from scripts.check_len_attenuverter_signal_fit import fit,evaluate,TRAIN,HOLDOUT,ORDERS,SCALE_HZ,LIMITS


def measure(directory,model_path):
    audit(source_review(directory)["ledger"])
    model=translate_linear_poly(model_bytes(model_path,TL074_SHA))
    cases=list(itertools.product((12,15),(False,True),(0,1),SOURCE_OHMS))
    decks={str(i):vendor_deck(model,(True,True),closed,driver,rs,rail)
           for i,(rail,closed,driver,rs) in enumerate(cases)}
    t=ac_responses(decks,TRAIN,probes=OUT_PROBES);h=ac_responses(decks,HOLDOUT,probes=OUT_PROBES)
    rows=[];sources=[];idle=[];switch=[]
    for i,(rail,closed,driver,rs) in enumerate(cases):
        tr=np.asarray(t[str(i)]);ho=np.asarray(h[str(i)])
        scope={"rail_v":rail,"switch_closed":closed,"driver":driver,"source_ohm":rs}
        joint=np.vstack((tr,ho))
        err=max(float(np.max(abs(joint[:,4]-joint[:,1]*closed))),float(np.max(abs(joint[:,5]-joint[:,3]*closed))))
        switch.append({**scope,"max_bus_port_residual_v":err,"pass":err<=IDLE_LIMIT})
        for j,port in enumerate(OUT_PROBES[:4]):
            context={**scope,"port":port}
            a=tr[:,j];b=ho[:,j]
            if driver!=j//2:
                z=float(max(np.max(abs(a)),np.max(abs(b))))
                idle.append({**context,"max_idle_v":z,"pass":z<=IDLE_LIMIT});continue
            sources.append({**context,"training_AC_v":[[float(v.real),float(v.imag)] for v in a],
                            "holdout_AC_v":[[float(v.real),float(v.imag)] for v in b]})
            for n,d in ORDERS:
                f=fit(TRAIN,a,n,d)
                row={**context,"order":[n,d],"fit":f,"holdout_pass":False}
                if f["status"]=="fit":
                    ratio=evaluate(f,HOLDOUT)/b
                    g=float(np.max(abs(20*np.log10(abs(ratio)))));ph=float(np.max(abs(np.angle(ratio,deg=True))))
                    row.update(max_gain_error_db=g,max_phase_error_deg=ph,
                               holdout_pass=g<=LIMITS[0] and ph<=LIMITS[1])
                rows.append(row)
    return {"scope":"bus_driver_translated_TL074_disjoint_four_buffer_fit_only","training_hz":TRAIN,"holdout_hz":HOLDOUT,
            "scale_hz":SCALE_HZ,"orders":ORDERS,"limits_db_deg":LIMITS,"idle_limit_v":IDLE_LIMIT,
            "basis_cases":len(cases),"AC_output_observations":len(cases)*(len(TRAIN)+len(HOLDOUT))*len(OUT_PROBES),
            "source":sources,"idle":idle,"bus_switch":switch,"results":rows,
            "whole_circuit_DSP_qualified":False,"actual_vendor_model_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl074",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074),separators=(",",":"),allow_nan=False))
