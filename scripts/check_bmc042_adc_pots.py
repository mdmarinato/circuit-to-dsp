"""BMC042 attack and decay ADC input potentiometer filter conditional AC."""
import argparse
import itertools
import json
import math
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc042_intake import pinned
from scripts.check_super_vcas_slider_cv import segment
from scripts.spice_decks import ac_responses
FRACTIONS=(0.,.25,.5,.75,1.)
LOADS=((1e6,1e6),(1e7,1e6),(1e9,1e9))
FREQS=(1,10,100,500,1000,10000,20000)
LIMIT=1e-8
PROBES=("attack","decay")
def deck(fa,fd,loads,mutant=False):
    lines=[".netlist","Vrail v5 0 AC 1"]
    for port,f,load in zip(PROBES,(fa,fd),loads):
        lines += [segment(port+"top","v5",port,(1-f)*100000),segment(port+"bottom",port,"0",f*100000),
                  f"C{port} {port} 0 "+(".1u"if mutant and port=="attack"else".01u"),f"R{port}load {port} 0 {load}"]
    return "\n".join(lines+[".end",""])
def reference(fa,fd,loads,hz):
    out=[]
    for f,l in zip((fa,fd),loads):
        r=100000*f*(1-f)
        z=1/(1/l+2j*math.pi*hz*1e-8)
        out.append(f*z/(r+z))
    return out
def measure(directory):
    d=pinned(directory);cases=list(itertools.product(FRACTIONS,FRACTIONS,LOADS))
    a=ac_responses({str(i):deck(*c)for i,c in enumerate(cases)},FREQS,probes=PROBES);rows=[]
    for i,(fa,fd,loads)in enumerate(cases):
        for hz,got in zip(FREQS,a[str(i)]):
            want=reference(fa,fd,loads,hz);err=max(abs(g-w)for g,w in zip(got,want))
            rows.append({"attack_electrical_fraction":fa,"decay_electrical_fraction":fd,"imposed_ADC_resistance_ohm":loads,
                         "frequency_hz":hz,"actual":[[v.real,v.imag]for v in got],"expected":[[v.real,v.imag]for v in want],
                         "max_error":float(err),"pass":err<=LIMIT})
    bad=ac_responses({"wrong":deck(.5,.5,LOADS[0],True)},(500,),probes=PROBES)["wrong"][0]
    error=abs(bad[0]-reference(.5,.5,LOADS[0],500)[0])
    if error<=LIMIT:raise ValueError("Wrong ADC filter capacitor escaped")
    return {"scope":"BMC042_conditional_attack_decay_ADC_pot_small_signal_AC",
            "source_sha256":sha256(d["documentation.pdf"]).hexdigest(),"rows":rows,"passes":sum(q["pass"]for q in rows),
            "limit":LIMIT,"wrong_ADC_cap_error":float(error),"max_unloaded_wiper_tau_s":25000*1e-8,
            "schematic_capacitor_values_not_installed_BOM_resolution":True,"actual_ADC_sampling_or_input_load_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
