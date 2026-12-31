"""Source-specific negative controls for the 5.6 pF Adder compensation path."""
import argparse
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_adder_signal_reference import checked_source,model_bytes,TL072_SHA,TL074_SHA,deck,LOADS,PROBES
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.spice_decks import ac_responses

FREQS=(20,125,1000,5000,10000,20000,40000)
def moved_cap(source):
    for i in (1,2):
        expected=f"CCOMP{i} raw{i} inv{i} 5.6p"
        replacement=f"CCOMP{i} out{i} inv{i} 5.6p"
        if source.count(expected)!=1:raise ValueError("Require unique source compensation record.")
        source=source.replace(expected,replacement)
    return source


def measure(m74,m72):
    variants={}
    for rail in (12,15):
        for driver in (1,4):
            a=deck(m74,m72,(True,)*6,driver,rail)
            variants[f"{rail}-{driver}-exact"]=a
            variants[f"{rail}-{driver}-omitted"]=deck(m74,m72,(True,)*6,driver,rail,cap_omitted=True)
            variants[f"{rail}-{driver}-moved"]=moved_cap(a)
    refs=ac_responses(variants,FREQS,probes=PROBES)
    rows=[]
    for rail in (12,15):
        for driver in (1,4):
            side=(driver-1)//3
            exact=np.asarray(refs[f"{rail}-{driver}-exact"])[:,side]
            for cap in ("omitted","moved"):
                diff=np.asarray(refs[f"{rail}-{driver}-{cap}"])[:,side]/exact
                rows.append({"rail":rail,"output":side+1,"control":cap,
                             "max_gain_difference_db":float(np.max(abs(20*np.log10(abs(diff))))),
                             "max_phase_difference_deg":float(np.max(abs(np.angle(diff,deg=True))))})
    return {"scope":"translated_vendor_signal_branch_compensation_negative_controls_only",
            "frequency_hz":FREQS,"loads_ohm":LOADS,"AC_output_observations":len(variants)*len(FREQS)*2,
            "results":rows,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--directory",type=Path,required=True);p.add_argument("--tl074",type=Path,required=True)
    p.add_argument("--tl072",type=Path,required=True)
    a=p.parse_args();checked_source(a.directory)
    m74=translate_linear_poly(model_bytes(a.tl074,TL074_SHA));m72=translate_linear_poly(model_bytes(a.tl072,TL072_SHA))
    print(json.dumps(measure(m74,m72),indent=2,allow_nan=False))
