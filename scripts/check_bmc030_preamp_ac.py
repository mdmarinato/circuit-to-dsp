"""BMC030 visible gain switch preamp and AC-coupled audio buffer."""
import argparse
import itertools
import json
import sys
from hashlib import sha256
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc030_intake import pinned
from scripts.check_super_vcas_slider_cv import segment
from scripts.spice_decks import ac_responses
SWITCH=(False,True)
FRACTIONS=(0.,.001,.01,.1,1.)
SOURCES=(0.,1000.,10000.)
LOADS=(10000.,100000.)
FREQS=(1,5,10,20,100,1000,10000,20000)
A=1e6
LIMIT=1e-6
PROBES=("plus","preamp","buffer","out")
def deck(closed,fraction,rs,load,mutant=False):
    return "\n".join([".netlist","Vinput src 0 AC 1",segment("source","src","jack",rs),"Cinput jack ac .1u",
        segment("switch","ac","plus",0 if closed and not mutant else 470000),"Rbias plus 0 100k","Rg minus 0 1k",
        segment("gain","preamp","minus",fraction*1e6),f"Epreamp preamp 0 plus minus {A}",
        "Cout preamp bufplus .1u","Rbias2 bufplus 0 100k",f"Ebuffer buffer 0 bufplus buffer {A}",
        "Rseries buffer out 1k",f"Rload out 0 {load}",".end",""])
def reference(closed,fraction,rs,load,hz):
    z=1/(2j*np.pi*hz*1e-7)
    plus=100000/(100000+rs+(0 if closed else 470000)+z)
    ideal_gain=1+fraction*1000
    preamp=plus*ideal_gain/(1+ideal_gain/A)
    buffer=preamp*100000/(100000+z)*A/(A+1)
    return plus,preamp,buffer,buffer*load/(1000+load)
def measure(directory):
    d=pinned(directory);cases=list(itertools.product(SWITCH,FRACTIONS,SOURCES,LOADS))
    got=ac_responses({str(i):deck(*c)for i,c in enumerate(cases)},FREQS,probes=PROBES);rows=[]
    for i,(closed,frac,rs,l)in enumerate(cases):
        for hz,a in zip(FREQS,got[str(i)]):
            want=reference(closed,frac,rs,l,hz);err=max(abs(x-y)for x,y in zip(a,want))
            rows.append({"switch_closed":closed,"gain_electrical_fraction":frac,"source_resistance_ohm":rs,"load_ohm":l,
                         "frequency_hz":hz,"actual":[[v.real,v.imag]for v in a],"expected":[[v.real,v.imag]for v in want],
                         "max_error":float(err),"pass":err<=LIMIT})
    bad=ac_responses({"wrong":deck(True,.01,1000.,10000.,True)},(1000,),probes=PROBES)["wrong"][0]
    err=abs(bad[-1]-reference(True,.01,1000.,10000.,1000)[-1])
    if err<=LIMIT:raise ValueError("Open switch mutation escaped")
    return {"scope":"BMC030_original_visible_input_gain_switch_and_coupled_audio_path_finite_ideal_small_signal",
            "source_sha256":sha256(d["documentation.pdf"]).hexdigest(),"rows":rows,"passes":sum(q["pass"]for q in rows),
            "limit":LIMIT,"finite_hypothetical_gain":A,"wrong_switch_mutation_error":float(err),
            "actual_opamp_headroom_and_mechanical_gain_taper_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
