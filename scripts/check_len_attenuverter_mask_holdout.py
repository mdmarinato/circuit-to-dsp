"""Frozen simplest passing Attenuverter signal fit against all jack masks.

The 1/2 basis fits are from both inputs patched and disjoint training/
holdout. Exercise source normalled connections and cross-channel summation
at eight new frequencies, no fit updates. Ideal +/-5 V reference remains
an explicit bench boundary; actual switching dynamics are not modeled.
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
from scripts.check_len_attenuverter_signal_fit import evaluate,TRAIN,HOLDOUT,LIMITS
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.spice_decks import ac_responses

FREQS=(50,250,850,2000,5500,12500,24000,36000)
IDLE_LIMIT=1e-8
FIT=ROOT/"database/source-revision-audits/len-attenuverter-signal-fit-233.json"


def qualified_fits():
    receipt=json.loads(FIT.read_text())
    rows=receipt["results"]
    selected={(v["rail_v"],tuple(v["gain_fraction"]),v["jack2_patched"],v["driver"],v["output"]):v["fit"]
              for v in rows if (v["numerator_order"],v["denominator_order"])==(1,2) and v["holdout_pass"]}
    if len(selected)!=30 or set(FREQS)&(set(receipt["training_hz"])|set(receipt["holdout_hz"])):
        raise ValueError("Independent fit population or frequency identity differs.")
    return selected


def predict(fits,rail,mask,fractions,driver):
    j1,j3,j2=mask
    a=bool(j1 and driver==1)
    b=bool(driver==2) if j3 else a
    h=np.zeros((len(FREQS),2),complex)
    for source,enabled in ((1,a),(2,b)):
        if enabled:
            for dest in (1,2):
                k=(rail,tuple(fractions),j2,source,dest)
                if k in fits:h[:,dest-1]+=evaluate(fits[k],FREQS)
    return h


def measure(directory,model_path):
    audit(source_review(directory)["ledger"])
    fits=qualified_fits()
    model=translate_linear_poly(model_bytes(model_path,TL074_SHA))
    decks={};cases=[]
    for rail,mask,fractions,driver in itertools.product((12,15),itertools.product((False,True),repeat=3),FRACTIONS,(1,2)):
        k=f"{rail}-{''.join(str(int(x)) for x in mask)}-{fractions[0]}-{driver}"
        decks[k]=vendor_deck(model,mask,fractions,driver,rail);cases.append((k,rail,mask,fractions,driver))
    actual=ac_responses(decks,FREQS,probes=("out1","out2"))
    rows=[]
    for k,rail,mask,fractions,driver in cases:
        pred=predict(fits,rail,mask,fractions,driver);real=np.asarray(actual[k])
        for side in (0,1):
            row={"rail_v":rail,"mask":mask,"gain_fraction":fractions,"driver":driver,"output":side+1,
                 "max_complex_error_v":float(np.max(abs(real[:,side]-pred[:,side])))}
            if np.max(abs(pred[:,side]))<IDLE_LIMIT:
                idle=float(np.max(abs(real[:,side])))
                row.update(active=False,max_idle_v=idle,pass_holdout=idle<=IDLE_LIMIT)
            elif np.any(abs(pred[:,side])<IDLE_LIMIT) or np.any(abs(real[:,side])<1e-15):
                row.update(active=True,pass_holdout=False,reason="near-zero frequency point cannot qualify a ratio")
            else:
                ratio=pred[:,side]/real[:,side]
                g=float(np.max(abs(20*np.log10(abs(ratio)))));p=float(np.max(abs(np.angle(ratio,deg=True))))
                row.update(active=True,max_gain_error_db=g,max_phase_error_deg=p,pass_holdout=g<=LIMITS[0] and p<=LIMITS[1])
            rows.append(row)
    return {"scope":"translated_TL074_frozen_basis_normal_mask_holdout_only","frequency_hz":FREQS,
            "fit_order":[1,2],"gain_phase_limits":LIMITS,"idle_limit_v":IDLE_LIMIT,
            "basis_cases":len(cases),"AC_output_observations":len(cases)*len(FREQS)*2,
            "results":rows,"whole_circuit_DSP_qualified":False,"actual_reference_qualified":False,
            "original_vendor_model_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl074",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074),indent=2,allow_nan=False))
