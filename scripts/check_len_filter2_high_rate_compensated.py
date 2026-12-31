"""Separate compensated-state accumulation candidate on retained refusal stimuli.

Change only state addition (Kahan-style residual), not fitted coefficients,
filter rate, causal FIR, source boundaries, settling or thresholds. CP431
remains a retained refusal; these are diagnostic repeats, not fresh holdouts.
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

from scripts.check_len_filter2_high_rate_native import CASES,FRACTION,Q,selected,source,compile_exact
from scripts.check_len_filter2_high_rate_causal import BASE,DELAY,HOLDOUT_TONES,FRESH_COMP_TONES,harness,parse
from scripts.check_len_filter2_joint_finite import finite_deck
from scripts.check_len_filter2_switch import measure as switch_review
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.spice_decks import ac_responses
from scripts.check_len_filter2_direct_causal import verdict

PRIOR_SHA="add3a581772ccb12e11c56949af16a0c22d2d563f6cc66845bbb8c715e2fd1c0"


def compensated_source(sections,mode,rate):
    original=source(sections,mode,rate)
    text=original
    for c in (1,2):
        for i in range(3):
            s=f"s{c}_{i}";u=f"u{c}_{i}";v=f"v{c}_{i}"
            for state,increment in ((s+"a",u),(s+"b",v)):
                declaration=f"  mem {state};"
                update=f"  {state} = {state} + {increment};"
                if text.count(declaration)!=1 or text.count(update)!=1:raise ValueError("Exact update seam differs.")
                text=text.replace(declaration,declaration+f"\n  mem {state}err;")
                text=text.replace(update,f"  val {state}inc = {increment} - {state}err;\n"
                    f"  val {state}next = {state} + {state}inc;\n"
                    f"  {state}err = ({state}next - {state}) - {state}inc;\n"
                    f"  {state} = {state}next;")
    return text


def measure(directory,model_path,*,tones=HOLDOUT_TONES):
    if tones not in (HOLDOUT_TONES,FRESH_COMP_TONES):raise ValueError("Unreviewed compensation test tones.")
    raw=(ROOT/"database/source-revision-audits/len-filter2-high-rate-causal-holdout-431.json").read_bytes()
    if sha256(raw).hexdigest()!=PRIOR_SHA:raise ValueError("Exact prior refusal receipt differs.")
    prior=json.loads(raw)["result"]
    switch_review(directory);model=translate_linear_poly(model_bytes(model_path,TL074_SHA))
    sections=selected();freqs=tuple(f for fs in tones for f in fs);sorted_freq=sorted(freqs)
    refs=ac_responses({f"{mode}-{d}":finite_deck(model,(True,True),d,
              ((mode,FRACTION,Q,.25),(mode,FRACTION,Q,.25)),1000,100000,12)
              for mode,_ in CASES for d in (0,1)},sorted_freq,probes=("out1","out2"))
    rows=[];hosts=[]
    for mode,rate in CASES:
        factor=rate//BASE;host=harness(factor,tones);prior_host=next(v for v in prior["hosts"] if v["mode"]==mode)
        if tones==HOLDOUT_TONES and sha256(host.encode()).hexdigest()!=prior_host["identity"]["harness_sha256"]:raise ValueError("Prior FIR/test harness changed.")
        src=compensated_source(sections,mode,rate)
        with compile_exact(src,host,rate) as (exe,identity):
            raw=subprocess.check_output([str(exe)],timeout=240)
            wire=subprocess.check_output([str(exe),"--wire"],timeout=240)
            if tones==HOLDOUT_TONES and sha256(wire).hexdigest()!=prior_host["wire_observations_sha256"]:
                raise ValueError("Wire control changed.")
        values,peak=parse(raw);wire_v,_=parse(wire)
        hosts.append({"mode":mode,"factor":factor,"identity":identity,"peak_v":peak,
                      "observations_sha256":sha256(raw).hexdigest(),"wire_observations_sha256":sha256(wire).hexdigest()})
        for k,f in enumerate(freqs):
            d=k//2;a=values[k,d];wr=wire_v[k,d+2]/a
            ref=np.asarray(refs[f"{mode}-{d}"])[sorted_freq.index(f)]
            for j in range(2):
                actual=values[k,j+2]/a
                rows.append({"mode":mode,"factor":factor,"driver":d+1,"output":j+1,"hz":f,"active":d==j,
                             "absolute":verdict(actual*np.exp(2j*np.pi*f*DELAY/BASE),ref[j],d==j),
                             "wire_relative":verdict(actual/wr,ref[j],d==j)})
    return {"scope":("actual_causal_compensated_state_candidate_repeat_of_prior_refusal_stimuli" if tones==HOLDOUT_TONES else "actual_causal_compensated_state_candidate_fresh_nominal_stimuli"),
            "prior_receipt_sha256":PRIOR_SHA,"original_refusals_retained":True,"fresh_holdout":tones!=HOLDOUT_TONES,
            "real_time_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run",
            "hosts":hosts,"observations":rows}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--directory",type=Path,required=True);p.add_argument("--tl074",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
