"""Conditional BMC021 output amplifier with author-optional limiter omitted."""
import argparse
import itertools
import json
import sys
from hashlib import sha256
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc021_intake import pinned
from scripts.check_super_vcas_slider_cv import segment
from scripts.spice_decks import ac_responses
SOURCES=(0.,100.,1000.)
LOADS=(10000.,100000.,1000000.)
FREQS=(1,5,10,20,100,1000,10000,20000)
A=1e6
LIMIT=1e-5
PROBES=("amp","out","minus")

def deck(rs,load,mutant=False):
    return "\n".join([".netlist","Vsource source 0 AC 1",segment("source","source","rec",rs),
        "Vwrong rec ac 0"if mutant else "Ccouple rec ac .1u","Rin ac minus 100k","Rfb amp minus 200k",
        f"Eamp amp 0 0 minus {A}","Rseries amp out 1k",f"Rload out 0 {load}",".end",""])

def reference(rs,load,hz):
    z=rs+100000+1/(2j*np.pi*hz*1e-7)
    amp=-200000/z
    return amp,amp*load/(1000+load),0j

def measure(directory):
    d=pinned(directory);cases=list(itertools.product(SOURCES,LOADS))
    actual=ac_responses({str(i):deck(*c)for i,c in enumerate(cases)},FREQS,probes=PROBES);rows=[]
    for i,(rs,load)in enumerate(cases):
        for hz,a in zip(FREQS,actual[str(i)]):
            want=reference(rs,load,hz);err=max(abs(x-y)for x,y in zip(a,want))
            rows.append({"imposed_source_resistance_ohm":rs,"load_ohm":load,"frequency_hz":hz,
                         "actual":[[x.real,x.imag]for x in a],"expected":[[x.real,x.imag]for x in want],
                         "max_error":float(err),"pass":err<=LIMIT})
    bad=ac_responses({"wrong":deck(1000.,10000.,True)},(5,),probes=PROBES)["wrong"][0]
    err=abs(bad[1]-reference(1000.,10000.,5)[1])
    if err<=LIMIT:raise ValueError("Missing original coupling capacitor escaped")
    return {"scope":"BMC021_conditional_AC_output_stage_author_optional_limiter_omitted",
            "source_sha256":sha256(d["documentation.pdf"]).hexdigest(),"probes":PROBES,"rows":rows,
            "passes":sum(r["pass"]for r in rows),"limit":LIMIT,"missing_cap_mutation_error":float(err),
            "author_optional_limiter_omitted":True,"actual_amplifier_or_Zener_dynamics_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
