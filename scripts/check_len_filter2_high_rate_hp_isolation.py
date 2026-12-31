"""Isolate retained 40 Hz HP refusal with exact kernel and single-tone control.

Removes only the other stimulus tones, not coefficients or scoring limits.
Original simultaneous causal refusal remains. No claimed corrected profile.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_filter2_high_rate_native import (selected,source,compile_exact,
    harness as direct_harness,FRESH_LOW_TONES)
from scripts.check_len_filter2_high_rate_causal import harness as causal_harness,parse,BASE,DELAY
from scripts.check_len_filter2_high_rate_lane_isolation import isolated_harness
from scripts.check_len_filter2_direct_causal import verdict
from scripts.check_len_filter2_joint_finite import finite_deck
from scripts.check_len_filter2_switch import measure as switch_review
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.spice_decks import ac_responses

DIRECT_SHA="5ca1877573928c71b5462eeac8112fbaa21365cb62238bf0d1d3f9199967bb2c"
CAUSAL_SHA="add3a581772ccb12e11c56949af16a0c22d2d563f6cc66845bbb8c715e2fd1c0"
RATE=6144000


def single_tone(text, native):
    text=isolated_harness(text,1,native=native)
    term="+A[1]*std::sin(theta[1]+P[1])"
    if text.count(term)!=1:raise ValueError("Exact tone seam differs.")
    return text.replace(term,"")


def measure(directory,model_path):
    for name,sha in (("len-filter2-high-rate-native-holdout-432.json",DIRECT_SHA),
                     ("len-filter2-high-rate-causal-holdout-431.json",CAUSAL_SHA)):
        if sha256((ROOT/"database/source-revision-audits"/name).read_bytes()).hexdigest()!=sha:
            raise ValueError("Exact prior result differs.")
    switch_review(directory)
    model=translate_linear_poly(model_bytes(model_path,TL074_SHA))
    ref=ac_responses({"hp":finite_deck(model,(True,True),0,
        (("hp",.8,.2,.25),("hp",.8,.2,.25)),1000,100000,12)},(40,),probes=("out1","out2"))["hp"][0][0]
    src=source(selected(),"hp",RATE)
    rows=[]
    for path,text in (("direct",direct_harness(RATE,FRESH_LOW_TONES)),
                      ("causal",causal_harness(RATE//BASE,FRESH_LOW_TONES))):
        native=path=="direct";host=single_tone(text,native)
        with compile_exact(src,host,RATE) as (exe,identity):
            raw=subprocess.check_output([str(exe)],timeout=240)
            wire=subprocess.check_output([str(exe),"--wire"],timeout=240) if not native else None
        values,peak=parse(raw);a=values[0,0];actual=values[0,2]/a
        absolute=actual if native else actual*np.exp(2j*np.pi*40*DELAY/BASE)
        row={"path":path,"identity":identity,"observation_sha256":sha256(raw).hexdigest(),
             "absolute":verdict(absolute,ref,True),"absent_channel_peak_zero":peak[1]==0}
        if wire is not None:
            wire_v,_=parse(wire);row["wire_relative"]=verdict(actual/(wire_v[0,2]/a),ref,True)
            row["wire_observations_sha256"]=sha256(wire).hexdigest()
        rows.append(row)
    return {"scope":"actual_HP_40Hz_single_tone_same_kernel_refusal_diagnostic",
            "prior_direct_sha256":DIRECT_SHA,"prior_causal_sha256":CAUSAL_SHA,
            "original_simultaneous_refusal_retained":True,"rows":rows,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--directory",type=Path,required=True);p.add_argument("--tl074",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
