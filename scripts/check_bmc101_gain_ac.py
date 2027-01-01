"""Conditional first gain stage with forced microphone-terminal source."""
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
FREQS=(5,20,50,100,250,1000,5000,10000,20000)
FRACTIONS=(0.,.1,.25,.5,1.)
SOURCES=(0.,1500.,33000.)
A=1e9
LIMIT=1e-7

def deck(fraction,source,omit_shunt=False):
    if omit_shunt:raise ValueError("Missing original 100k DC return")
    return "\n".join([".netlist","Vinput forced 0 DC 0 AC 1",
        segment("source","forced","mic",source),"Ccouple mic plus .1u",
        "Rinput plus 0 100k","Rleg minus 0 2.2k",
        segment("feedback","out","minus",fraction*1e6),f"Eamp out 0 plus minus {A}",".end",""])

def reference(fraction,source,f):
    h=100000/(source+100000+1/(2j*math.pi*f*1e-7))
    beta=2200/(2200+fraction*1e6)
    return h, h*A/(1+A*beta)

def measure(directory):
    d=pinned(directory);cases=list(itertools.product(FRACTIONS,SOURCES))
    variants={str(i):deck(*c)for i,c in enumerate(cases)}
    # The original input resistor provides the DC return; without it the
    # positive input floats. Reject this structural alternative before solve.
    try:deck(.5,33000,True)
    except ValueError:pass
    else:raise ValueError("Missing input DC return accepted")
    got=ac_responses(variants,FREQS,probes=("plus","out"))
    rows=[]
    for i,(fraction,source) in enumerate(cases):
        for f,actual in zip(FREQS,got[str(i)]):
            want=reference(fraction,source,f);error=max(abs(a-b)for a,b in zip(actual,want))
            rows.append({"electrical_fraction":fraction,"imposed_source_ohm":source,"frequency_hz":f,
                         "expected":[[v.real,v.imag]for v in want],"actual":[[v.real,v.imag]for v in actual],
                         "max_error_v_per_v":error,"pass":error<=LIMIT})
    return {"scope":"BMC101_original_first_gain_finite_ideal_AC_forced_source_boundary",
            "source_sha256":sha256(d["documentation.pdf"]).hexdigest(),"rows":rows,"passes":sum(q["pass"]for q in rows),
            "limit_v_per_v":LIMIT,"maximum_ideal_closed_loop_gain":1+1e6/2200,
            "missing_100k_DC_return_refused":True,"actual_capsule_and_pot_taper_qualified":False,
            "actual_TL074_headroom_or_full_path_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
