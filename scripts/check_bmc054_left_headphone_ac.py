"""Visible left headphone branch, ideal capacitors with forced resistive loads."""
import itertools
import json
import math
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_super_vcas_slider_cv import segment
from scripts.spice_decks import ac_responses
A=1e9
FRACTIONS=(0.,.1,.5,.9,1.)
LOADS=(16.,32.,80.,300.,1000.)
FREQS=(20,50,100,250,1000,5000,20000)
LIMIT=1e-7
PROBES=("wiper","buf","HL")
def deck(frac,load):
    return "\n".join([".netlist","Vdrive mixL 0 DC 0 AC 1","Rfeed mixL top 1k",
        segment("upper","top","wiper",(1-frac)*100000),segment("lower","wiper","0",frac*100000),
        "Gamp 0 internal wiper buf 1","Ramp internal 0 1e9","Ebuffer buf 0 internal 0 1",
        "Rseries buf capL 10","Cfirst capL middle 47u","Csecond HL middle 47u",f"Rhead HL 0 {load}",".end",""])
def reference(frac,load,f):
    w=frac*100000/101000;b=w*A/(A+1)
    h=b*load/(load+10+2/(2j*math.pi*f*47e-6))
    return w,b,h
def measure():
    cases=list(itertools.product(FRACTIONS,LOADS))
    got=ac_responses({str(i):deck(*c)for i,c in enumerate(cases)},FREQS,probes=PROBES)
    rows=[]
    for i,(frac,load)in enumerate(cases):
        for f,a in zip(FREQS,got[str(i)]):
            w=reference(frac,load,f);err=max(abs(x-y)for x,y in zip(a,w))
            rows.append({"electrical_fraction":frac,"imposed_load_ohm":load,"frequency_hz":f,
                         "actual":[[q.real,q.imag]for q in a],"expected":[[q.real,q.imag]for q in w],"max_error_v_per_v":err,"pass":err<=LIMIT})
    return {"scope":"BMC054_visible_left_headphone_ideal_AC_forced_resistive_load_not_right_HVOL",
            "rows":rows,"passes":sum(r["pass"]for r in rows),"limit_v_per_v":LIMIT,
            "equal_ideal_series_capacitance_f":23.5e-6,"actual_cap_polarity_leakage_and_TL074_drive_qualified":False,
            "right_headphone_volume_contact_net_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
