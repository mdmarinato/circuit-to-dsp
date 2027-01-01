"""Conditional mismatched dual-gang electrical positions and independent poles."""
import argparse
import itertools
import json
import sys
from hashlib import sha256
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc032_intake import pinned
from scripts.check_bmc032_core_ac import PROBES,A
from scripts.spice_decks import ac_responses
PAIRS=((0.,.01),(.01,0.),(.2,.23),(.5,.4),(.99,1.),(.25,.9))
RES=(0.,.5,1.)
FREQS=(10,50,100,500,1000,5000,10000,20000)
LIMIT=1e-5

def deck(pair,res,mutant=False):
    fbp,flp=pair;upper=1000+(1-res)*100000;lower=4700+res*100000
    rbp=470+fbp*100000;rlp=470+(fbp if mutant else flp)*100000
    return "\n".join([".netlist","Vdry dry 0 AC 1","Rdry dry dplus 10k",f"Rresupper bp dplus {upper}",f"Rreslower dplus 0 {lower}",
                       "Rdf diff dminus 10k","Rlow lp dminus 10k",f"Ediff diff 0 dplus dminus {A}",
                       f"Rbp diff bpminus {rbp}","Cbp bpminus bp .02u",f"Ebp bp 0 0 bpminus {A}",
                       f"Rlp bp lpminus {rlp}","Clp lpminus lp .02u",f"Elp lp 0 0 lpminus {A}",".end",""])

def parameters(pair,res):
    fbp,flp=pair
    upper=1000+(1-res)*100000;lower=4700+res*100000
    g=1/10000+1/upper+1/lower;alpha=2/10000/g;beta=2/upper/g
    kb=1/((470+fbp*100000)*20e-9);kl=1/((470+flp*100000)*20e-9)
    omega=np.sqrt(kb*kl);q=omega/(beta*kb)
    return alpha,beta,kb,kl,omega,q
def reference(pair,res,hz):
    alpha,beta,kb,kl,_,_=parameters(pair,res)
    s=2j*np.pi*hz;bp=-alpha*kb*s/(s*s+beta*kb*s+kb*kl);lp=-kl*bp/s
    plus=(alpha+beta*bp)/2;diff=2*plus-lp
    return plus,diff,bp,lp
def measure(directory):
    d=pinned(directory);cases=list(itertools.product(PAIRS,RES));a=ac_responses({str(i):deck(*c)for i,c in enumerate(cases)},FREQS,probes=PROBES);rows=[]
    for i,(pair,res)in enumerate(cases):
        alpha,beta,kb,kl,omega,q=parameters(pair,res);poles=np.roots([1.,beta*kb,kb*kl])
        for hz,got in zip(FREQS,a[str(i)]):
            want=reference(pair,res,hz);err=max(abs(x-y)for x,y in zip(got,want))
            rows.append({"forced_electrical_gang_pair":pair,"resonance_electrical_fraction":res,"frequency_hz":hz,
                         "ideal_center_hz":float(omega/(2*np.pi)),"ideal_q":float(q),"ideal_poles":[[p.real,p.imag]for p in poles],
                         "actual":[[v.real,v.imag]for v in got],"expected":[[v.real,v.imag]for v in want],
                         "max_error":float(err),"pass":err<=LIMIT})
    p=(.25,.9);res=.5
    wrong=ac_responses({"wrong":deck(p,res,True)},(1000,),probes=PROBES)["wrong"][0];err=abs(wrong[2]-reference(p,res,1000)[2])
    if err<=LIMIT:raise ValueError("Incorrect forced ganged equality escaped")
    return {"scope":"BMC032_conditional_unequal_electrical_gang_positions_holdout",
            "source_sha256":sha256(d["documentation.pdf"]).hexdigest(),"rows":rows,"passes":sum(q["pass"]for q in rows),
            "limit":LIMIT,"forced_equal_gang_mutation_error":float(err),"all_ideal_poles_negative_real":all(z[0]<0 for q in rows for z in q["ideal_poles"]),
            "forced_pairs_not_manufacturer_tracking_tolerance":True,"actual_gang_tracking_or_loop_stability_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
