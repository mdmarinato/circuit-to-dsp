"""BMC032 original visible two-integrator loop, conditional ideal AC."""
import argparse
import itertools
import json
import math
import sys
from hashlib import sha256
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc032_intake import pinned
from scripts.check_super_vcas_slider_cv import segment
from scripts.spice_decks import ac_responses
FREQ_FRACTIONS=(0.,.1,.5,1.)
RES_FRACTIONS=(0.,.1,.5,.9,1.)
FREQS=(10,20,50,100,500,1000,5000,10000,20000)
A=1e9
LIMIT=1e-5
PROBES=("dplus","diff","bp","lp")
def deck(frequency,res,mutant=False):
    upper=1000+(1-res)*100000;lower=4700+res*100000;r=470+frequency*100000
    return "\n".join([".netlist","Vdry dry 0 AC 1","Rdry dry dplus 10k",f"Rresupper bp dplus {upper}",f"Rreslower dplus 0 {lower}",
                       "Rdf diff dminus 10k","Rlow lp dminus 10k",f"Ediff diff 0 dplus dminus {A}",
                       f"Rbp diff bpminus {r}","Cbp bpminus bp .02u",f"Ebp bp 0 0 bpminus {A}",
                       f"Rlp "+("diff"if mutant else"bp")+f" lpminus {r}","Clp lpminus lp .02u",f"Elp lp 0 0 lpminus {A}",".end",""])
def parameters(frequency,res):
    upper=1000+(1-res)*100000;lower=4700+res*100000;g=1/10000+1/upper+1/lower
    alpha=2/10000/g;beta=2/upper/g;k=1/((470+100000*frequency)*20e-9)
    omega=k;q=1/beta
    return alpha,beta,k,omega,q

def reference(frequency,res,hz):
    alpha,beta,k,_,_=parameters(frequency,res)
    s=2j*np.pi*hz;bp=-alpha*k*s/(s*s+beta*k*s+k*k);lp=-k*bp/s
    plus=(alpha+beta*bp)/2;diff=2*plus-lp
    return plus,diff,bp,lp
def measure(directory):
    d=pinned(directory);cases=list(itertools.product(FREQ_FRACTIONS,RES_FRACTIONS))
    got=ac_responses({str(i):deck(*c)for i,c in enumerate(cases)},FREQS,probes=PROBES);rows=[]
    for i,(freq,res)in enumerate(cases):
        alpha,beta,k,omega,q=parameters(freq,res);poles=np.roots([1.,beta*k,k*k])
        for hz,actual in zip(FREQS,got[str(i)]):
            want=reference(freq,res,hz);err=max(abs(a-b)for a,b in zip(actual,want))
            rows.append({"dual_gang_equal_electrical_fraction":freq,"resonance_electrical_fraction_from_lower":res,
                         "frequency_hz":hz,"ideal_center_hz":omega/(2*np.pi),"ideal_q":q,"ideal_poles":[[z.real,z.imag]for z in poles],
                         "actual":[[z.real,z.imag]for z in actual],"expected":[[z.real,z.imag]for z in want],
                         "max_error":float(err),"pass":err<=LIMIT})
    wrong=ac_responses({"wrong":deck(.5,.5,True)},(500,),probes=PROBES)["wrong"][0];err=abs(wrong[2]-reference(.5,.5,500)[2])
    if err<=LIMIT:raise ValueError("Wrong lowpass drive mutation escaped")
    return {"scope":"BMC032_visible_two_integrator_core_conditional_ideal_AC_equal_ganged_electrical_positions",
            "source_sha256":sha256(d["documentation.pdf"]).hexdigest(),"probes":PROBES,"rows":rows,
            "passes":sum(q["pass"]for q in rows),"limit":LIMIT,"wrong_integrator_input_error":float(err),
            "all_ideal_poles_negative_real":all(p[0]<0 for q in rows for p in q["ideal_poles"]),
            "physical_pot_tracking_or_opamp_loop_stability_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
