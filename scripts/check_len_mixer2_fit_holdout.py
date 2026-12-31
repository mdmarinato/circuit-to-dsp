"""Frozen 3/4 finite fit replay over selected jack states, no refit."""
import argparse
import itertools
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_mixer2_signal_fit import evaluate,TRAIN,HOLDOUT,PORTS,LIMITS,IDLE_LIMIT
from scripts.check_len_mixer2_vendor_open import vendor_deck,source_review,model_bytes,TL074_SHA,translate_linear_poly,ac_responses,FRACTIONS,PATTERNS

FREQS=(90,460,975,2600,6800,14250,25750,36600)
FIT=ROOT/"database/source-revision-audits/len-mixer2-signal-fit-265.json"
ORDER=(3,4)


def qualified_fits():
    r=json.loads(FIT.read_text())
    if set(FREQS)&(set(r["training_hz"])|set(r["holdout_hz"])):raise ValueError("Holdout overlaps fit grids.")
    a={(v["rail_v"],tuple(v["pot_resistance_fractions"]),v["output1_patched"],v["driver"],v["port"]):v["fit"]
       for v in r["results"] if tuple(v["order"])==ORDER and v["holdout_pass"]}
    if len(a)!=72:raise ValueError("Complete frozen finite-path fit population missing.")
    return a


def predict(fits,rail,mask,q,patched,drv,port):
    key=(rail,q,patched,drv,port)
    return evaluate(fits[key],FREQS) if mask[drv] and key in fits else np.zeros(len(FREQS),complex)


def measure(directory,model_path,*,patterns=PATTERNS):
    if not patterns or any(len(v)!=6 or any(type(x) is not bool for x in v) for v in patterns) or len(set(patterns))!=len(patterns):
        raise ValueError("Require unique exact boolean mask population.")
    if source_review(directory)["coverage"]["observed_contact_count"]!=226:raise ValueError("Source ledger differs.")
    model=translate_linear_poly(model_bytes(model_path,TL074_SHA));fits=qualified_fits()
    cases=list(itertools.product((12,15),patterns,(False,True),FRACTIONS,range(6)))
    actual=ac_responses({str(i):vendor_deck(model,mask,patched,q,driver,rail)
                         for i,(rail,mask,patched,q,driver) in enumerate(cases)},FREQS,probes=PORTS)
    rows=[]
    for i,(rail,mask,patched,q,driver) in enumerate(cases):
        obs=np.asarray(actual[str(i)])
        for j,port in enumerate(PORTS):
            target=obs[:,j];pred=predict(fits,rail,mask,q,patched,driver,port)
            active=bool(np.max(abs(pred))>IDLE_LIMIT)
            row={"rail_v":rail,"jack_patched":mask,"pot_resistance_fractions":q,"output1_patched":patched,
                 "driver":driver,"port":port,"active":active,"max_complex_error_v":float(np.max(abs(pred-target)))}
            if active and np.min(abs(pred))>1e-15 and np.min(abs(target))>1e-15:
                ratio=pred/target;g=float(np.max(abs(20*np.log10(abs(ratio)))));ph=float(np.max(abs(np.angle(ratio,deg=True))))
                row.update(max_gain_error_db=g,max_phase_error_deg=ph,pass_holdout=g<=LIMITS[0] and ph<=LIMITS[1])
            elif not active:
                idle=float(max(np.max(abs(target)),np.max(abs(pred))));row.update(max_idle_v=idle,pass_holdout=idle<=IDLE_LIMIT)
            else:row.update(pass_holdout=False,reason="Near-zero expected or actual active path.")
            rows.append(row)
    return {"scope":"frozen_open_detector_mixer2_finite_3_4_selected_mask_holdout","frequency_hz":FREQS,
            "fit_order":ORDER,"limits_db_deg":LIMITS,"idle_limit_v":IDLE_LIMIT,"input_masks":patterns,
            "basis_cases":len(cases),"AC_output_observations":len(cases)*len(FREQS)*len(PORTS),
            "results":rows,"refitted":False,"all_input_masks_tested":False,"actual_detector_qualified":False,
            "whole_circuit_DSP_qualified":False,"actual_vendor_model_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl074",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074),separators=(",",":"),allow_nan=False))
