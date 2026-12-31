"""Quantify a wrong feedback pickup on the separately translated TL074 reference."""
import argparse
import json
from pathlib import Path
import sys

import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_buff_mult_tl074 import (
    verified_inputs, translate_linear_poly, deck, LOADS, PROBES, SOURCE_SHA, MODEL_SHA)
from scripts.spice_decks import ac_responses

FREQUENCIES=(20,125,500,1000,5000,10000,15000,20000)


def move_feedback_before_series_resistor(source):
    """A deliberately wrong topology, never a replacement for the original."""
    for i in range(1,7):
        node="in1" if i<=3 else "in2"
        exact=f"XU{i} {node} o{i} vplus vminus raw{i} TL074"
        mutant=f"XU{i} {node} raw{i} vplus vminus raw{i} TL074"
        if source.count(exact)!=1:
            raise ValueError("Feedback negative control did not identify exactly one source branch.")
        source=source.replace(exact,mutant)
    return source


def measure_feedback(model):
    variants={}
    for rail in (12,15):
        for side in (0,1):
            src=deck(model,(True,True),side,rail)
            variants[f"{rail}-{side}-original"]=src
            variants[f"{rail}-{side}-mutant"]=move_feedback_before_series_resistor(src)
    references=ac_responses(variants,FREQUENCIES,probes=PROBES)
    observed=[]
    for rail in (12,15):
        for side in (0,1):
            actual=np.asarray(references[f"{rail}-{side}-original"])
            wrong=np.asarray(references[f"{rail}-{side}-mutant"])
            # Evaluate only the three outputs on the driven input.
            for i in range(side*3,side*3+3):
                y=actual[:,2+i]/actual[:,side]
                m=wrong[:,2+i]/wrong[:,side]
                delta=20*np.log10(np.abs(m/y))
                expected=20*np.log10(LOADS[i]/(LOADS[i]+270))
                observed.append({"rail_v":rail,"output":i+1,"load_ohm":LOADS[i],
                    "delta_at_20hz_db":float(delta[0]),
                    "ideal_local_sense_divider_db":float(expected),
                    "max_abs_delta_db":float(np.max(np.abs(delta))),
                    "max_remote_phase_deg":float(np.max(np.abs(np.angle(y,deg=True))))})
                if abs(delta[0]-expected)>.002 or expected>=-.01 or delta[0]>=-.01:
                    raise ValueError("Wrong-feedback control was not distinguished.")
    return {"scope":"separate_translated_TL074_wrong_feedback_control_only",
            "native_source_sha256":SOURCE_SHA,"vendor_model_sha256":MODEL_SHA,
            "frequency_hz":FREQUENCIES,"configurations":len(variants),
            "all_output_AC_values":len(variants)*len(FREQUENCIES)*6,
            "observations":observed,"unmodified_vendor_model_qualified":False,
            "physical_fidelity":"not_run","DSP_qualified":False}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--schematic",required=True,type=Path)
    p.add_argument("--model",required=True,type=Path)
    a=p.parse_args()
    _,model=verified_inputs(a.schematic,a.model)
    print(json.dumps(measure_feedback(translate_linear_poly(model)),indent=2,allow_nan=False))
