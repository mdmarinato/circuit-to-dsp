"""Conditional BMC030 return pot, buffer and two series opposite electrolytics."""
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
FRACTIONS=(0.,.25,.5,.75,1.)
SOURCES=(0.,1000.,10000.)
LOADS=(1000.,10000.,100000.)
FREQS=(1,5,10,20,100,1000,10000,20000)
A=1e6
LIMIT=1e-7
PROBES=("wiper","buffer","mid","out")

def deck(frac,rs,load,mutant=False):
    return "\n".join([".netlist","Vinput src 0 AC 1",segment("source","src","rin",rs),
                       segment("upper","rin","wiper",100000*(1-frac)),segment("lower","wiper","0",100000*frac),
                       f"Ebuffer buffer 0 wiper buffer {A}","Cfirst buffer mid 10u",
                       "Vwrong out mid 0"if mutant else "Csecond out mid 10u",f"Rload out 0 {load}",".end",""])

def reference(frac,rs,load,hz):
    wiper=frac*100000/(100000+rs);buffer=wiper*A/(A+1)
    z=1/(2j*np.pi*hz*10e-6);current=buffer/(load+2*z)
    out=current*load;mid=out+current*z
    return wiper,buffer,mid,out

def measure(directory):
    d=pinned(directory);cases=list(itertools.product(FRACTIONS,SOURCES,LOADS))
    actual=ac_responses({str(i):deck(*c)for i,c in enumerate(cases)},FREQS,probes=PROBES);rows=[]
    for i,(frac,rs,load)in enumerate(cases):
        for hz,a in zip(FREQS,actual[str(i)]):
            want=reference(frac,rs,load,hz);err=max(abs(x-y)for x,y in zip(a,want))
            rows.append({"electrical_fraction":frac,"source_resistance_ohm":rs,"imposed_return_load_ohm":load,
                         "frequency_hz":hz,"actual":[[x.real,x.imag]for x in a],"expected":[[x.real,x.imag]for x in want],
                         "max_error":float(err),"pass":err<=LIMIT})
    bad=ac_responses({"wrong":deck(1.,1000.,1000.,True)},(20,),probes=PROBES)["wrong"][0]
    err=abs(bad[-1]-reference(1.,1000.,1000.,20)[-1])
    if err<=LIMIT:raise ValueError("Missing second series capacitor escaped")
    return {"scope":"BMC030_visible_return_conditional_small_signal_ideal_series_capacitors",
            "source_sha256":sha256(d["documentation.pdf"]).hexdigest(),"rows":rows,"passes":sum(r["pass"]for r in rows),
            "limit":LIMIT,"second_cap_short_mutation_error":float(err),"ideal_series_capacitance_f":5e-6,
            "actual_midpoint_DC_bias_and_leakage_qualified":False,"actual_polar_electrolytic_and_opamp_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
