"""Actual isolated passive rate/square/comparator input network diagnostics.

Exact nominal resistor and capacitor values from the original contact ledger.
Ideal independent AC feedback/range drives, an ideal virtual-ground port for
the 300k timing input, fixed resistance splits instead of an inferred knob
curve, and explicit external square loads. No comparator, oscillator, timing
capacitor switch behavior, BJT sine shaping, startup, or hardware model.
"""
import argparse
from hashlib import sha256
import itertools,json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_lfo_analog_topology import measure as topology
from scripts.spice_decks import ac_responses

FRACTIONS=(0.,.1,.5,.9,1.)
LOADS=(10000,100000)
FREQS=(.01,1,170,1000,20000)
DRIVES=("feedback","range")
LIMIT=1e-10


def deck(fraction,load,drive):
    top=100000*(1-fraction);bottom=220+100000*fraction
    rows=[".netlist",f"Vfeedback fb 0 AC {int(drive=='feedback')}",
          f"VdriveRange rang 0 AC {int(drive=='range')}",
          "Vbias rail 0 DC 12", "Rtiming rate 0 300k",
          f"Rbottom rate 0 {bottom:.17g}",
          f"Rtop fb rate {top:.17g}" if top else "Vtop fb rate 0",
          "R5 fb square 11k","R6 square 0 10k",f"Rload square 0 {load}",
          "R2 rang summing 100k","R3 rail summing 4.7meg","R4 fb summing 200k",
          "C3 fb summing 47p",".end",""]
    return "\n".join(rows)


def reference(fraction,load,drive,frequency):
    top=100000*(1-fraction);bottom=220+100000*fraction
    rate_load=1/(1/bottom+1/300000)
    sq_load=1/(1/10000+1/load)
    vfb=int(drive=="feedback");vr=int(drive=="range")
    yfb=1/200000+2j*np.pi*frequency*47e-12
    yr=1/100000;ybias=1/4700000
    return [vfb*rate_load/(top+rate_load),vfb*sq_load/(11000+sq_load),
            (vfb*yfb+vr*yr)/(yfb+yr+ybias)]


def measure(directory):
    observed=topology(directory)
    ledger={p["ref"]:p for p in observed["ledger"]}
    # The independent analytic equations are only applicable to two literal
    # symmetric copies of this exact subset.
    for offset,capoff,pot,floor in ((0,0,"RV3","R41"),(20,4,"RV4","R43")):
        for n,v in ((1,"300K"),(2,"100K"),(3,"4M7"),(4,"200K"),(5,"11K"),(6,"10K")):
            if ledger[f"R{n+offset}"]["value"]!=v:raise ValueError("Exact passive value differs.")
        if ledger[f"C{3+capoff}"]["value"]!="47P" or ledger[pot]["value"]!="100K" or ledger[floor]["value"]!="220R":
            raise ValueError("Exact passive values differ.")
    cases=list(itertools.product(FRACTIONS,LOADS,DRIVES))
    variants={str(i):deck(f,l,d) for i,(f,l,d) in enumerate(cases)}
    variants["wrong_floor"]=deck(0.,100000,"feedback").replace("Rbottom rate 0 220","Rbottom rate 0 2200")
    variants["omit_feedforward"]=deck(.5,100000,"feedback").replace("C3 fb summing 47p\n","")
    actual=ac_responses(variants,FREQS,probes=("rate","square","summing"))
    rows=[]
    for i,(fraction,load,drive) in enumerate(cases):
        target=np.asarray([reference(fraction,load,drive,f) for f in FREQS])
        error=float(np.max(abs(np.asarray(actual[str(i)])-target)))
        rows.append({"resistance_fraction":fraction,"square_load_ohm":load,"drive":drive,
                     "max_complex_error_v":error,"pass":error<=LIMIT})
    neg=[]
    for name,fraction,load,drive in (("wrong_floor",0.,100000,"feedback"),("omit_feedforward",.5,100000,"feedback")):
        error=float(np.max(abs(np.asarray(actual[name])-np.asarray([reference(fraction,load,drive,f) for f in FREQS]))))
        neg.append({"control":name,"max_complex_error_v":error,"refused":error>LIMIT})
    return {"scope":"actual_isolated_LFO_passive_rate_square_comparator_network_only",
            "observed_channels_symmetric":2,"frequencies_hz":FREQS,"limit_v":LIMIT,"rows":rows,
            "observations":len(rows)*len(FREQS)*3,"negative_controls":neg,
            "actual_pot_curve_qualified":False,"oscillation_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),sort_keys=True,separators=(",",":"),allow_nan=False))
