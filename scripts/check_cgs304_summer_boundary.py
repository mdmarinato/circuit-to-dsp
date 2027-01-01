"""Generic inverting-summer educational boundary; no manufacturer drawing or complete netlist."""
import argparse,itertools,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_cgs304_intake import measure as intake
from scripts.spice_decks import ac_responses

FREQS=(20,100,440,1000,5000,10000,20000,40000,60000)
CAPS=(0.,47e-12)
SOURCE_R=(0.,1000.)
VECTORS=tuple(tuple(float(i==j)for i in range(6))for j in range(6))+((1.,-.5,.25,-.125,.0625,-.03125),(1.,-1.,1.,-1.,1.,-1.))
A=1e6
LIMIT=1e-8

def deck(vector,cap,source_r,*,omit_index=None):
    rows=[".netlist",f"Eamp out 0 0 sum {A:.17g}","Rfeedback out sum 100k"]
    if cap:rows += [f"Coptional out sum {cap:.17g}"]
    for i,v in enumerate(vector):
        if i!=omit_index:
            rows += [f"Vdrive{i} input{i} 0 AC {abs(v):.17g} {180 if v<0 else 0}",
                     f"Rinput{i} input{i} sum {100000+source_r:.17g}"]
    return "\n".join([*rows,".end",""])

def reference(vector,cap,source_r,freq):
    conductance=1/(100000+source_r)
    y=1/100000+2j*np.pi*freq*cap
    signal=sum(vector)*conductance
    summing=signal/(len(vector)*conductance+(1+A)*y)
    return [-A*summing,summing]

def measure(directory):
    r=intake(directory)
    if r["manual_partial_topology"]["signal_input_count"]!=6 or r["manual_partial_topology"]["actual_optional_population"]is not None:
        raise ValueError("Original stage boundary differs")
    conditions=list(itertools.product(VECTORS,CAPS,SOURCE_R))
    values=ac_responses({str(i):deck(v,c,s)for i,(v,c,s)in enumerate(conditions)},FREQS,probes=("out","sum"))
    rows=[]
    for i,(v,c,s)in enumerate(conditions):
        for freq,actual in zip(FREQS,values[str(i)]):
            expect=reference(v,c,s,freq)
            err=float(max(abs(np.asarray(actual)-expect)))
            rows.append({"forced_input_vector":v,"hypothetical_optional_feedback_cap_F":c,
                         "hypothetical_source_resistance_ohm":s,"frequency_Hz":freq,
                         "actual_complex_V_per_V":[[z.real,z.imag]for z in actual],
                         "independent_finite_gain_complex":[[z.real,z.imag]for z in expect],
                         "max_error":err,"pass":err<=LIMIT})
    wrong=ac_responses({"wrong":deck(VECTORS[5],0.,0.,omit_index=5)},(1000,),probes=("out","sum"))["wrong"][0]
    neg=float(max(abs(np.asarray(wrong)-reference(VECTORS[5],0.,0.,1000.))))
    if neg<=LIMIT:raise ValueError("Omitted input escaped")
    return {"scope":"generic_standard_six_input_inverting_summer_conditional_transfer_only",
            "limit":LIMIT,"hypothetical_finite_gain":A,"cases":len(rows),"passes":sum(v["pass"]for v in rows),
            "rows":rows,"omitted_input_5_error":neg,"actual_optional_population":None,
            "actual_TL072_and_source_load_qualified":False,"manufacturer_drawing_redistributed":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
