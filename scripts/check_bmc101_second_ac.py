"""Forced open-zener small-signal BMC101 second stage, literal ratio."""
import argparse
import itertools
import json
import math
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc101_intake import pinned
from scripts.spice_decks import ac_responses
from scripts.check_super_vcas_slider_cv import segment
FREQS=(10,20,50,100,250,1000,5000,10000,20000)
SOURCES=(0.,1000.,10000.)
LOADS=(1000.,10000.,100000.)
A=1e9
LIMIT=1e-7

def deck(source,load):
    return "\n".join([".netlist","Vinput forced 0 DC 0 AC 1",segment("source","forced","first_out",source),
        "Ccouple first_out coupling .1u","Rinput coupling minus 10k","Rfeedback minus out 47k",
        f"Eamp out 0 0 minus {A}","Rseries out aud 1k",f"Rload aud 0 {load}",".end",""])

def reference(source,load,f):
    z=source+10000+1/(2j*math.pi*f*1e-7)
    out=-A*47000/(47000+(A+1)*z)
    return out,out*load/(load+1000)

def measure(directory):
    d=pinned(directory);cases=list(itertools.product(SOURCES,LOADS))
    got=ac_responses({str(i):deck(*c)for i,c in enumerate(cases)},FREQS,probes=("out","aud"))
    rows=[]
    for i,(source,load)in enumerate(cases):
        for f,actual in zip(FREQS,got[str(i)]):
            want=reference(source,load,f);err=max(abs(a-b)for a,b in zip(actual,want))
            rows.append({"imposed_first_source_ohm":source,"output_load_ohm":load,"frequency_hz":f,
                         "expected":[[v.real,v.imag]for v in want],"actual":[[v.real,v.imag]for v in actual],
                         "max_error_v_per_v":err,"pass":err<=LIMIT})
    return {"scope":"BMC101_original_second_inverting_stage_conditional_open_zener_and_envelope_diode_AC",
            "source_sha256":sha256(d["documentation.pdf"]).hexdigest(),"rows":rows,"passes":sum(r["pass"]for r in rows),
            "limit_v_per_v":LIMIT,"literal_unloaded_resistor_ratio":-4.7,"prose_approximation":-5,
            "actual_zener_or_envelope_diode_state_qualified":False,"actual_TL074_or_headroom_qualified":False,
            "whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
