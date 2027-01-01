"""Literal absolute-difference recombiner with explicit diode states."""
import itertools
import json
import sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_level_dc import spice
A=100000.
LIMIT=1e-7
VALUE=(-8.,-2.,-.1,.1,2.,8.)
DROPS=(0.,.5,.8)
LOADS=(10000.,100000.)
PROBES=("m","raw","half","s","amp","out","i(von)")
def reference(x,d,l):
    # m, raw, half, s, amp, and scaled forward current (100k*I).
    M=np.array([[1,1/A,0,0,0,0],[0,0,0,1,1/A,0],
        [2,0,-1,0,0,-1 if x<0 else 0],[-1,0,2,-1,0,0 if x<0 else 1],
        [0,0,-1,2.5,-1,0],[-1,1,0,0,0,0]if x<0 else [0,-1,1,0,0,0]],dtype=float)
    z=np.linalg.solve(M,[0.,0.,x,0.,.5*x,d]);z[-1]/=100000
    return [*z[:5],z[4]*l/(l+1000),z[5]]
def deck(x,d,l):
    if x==0:raise ValueError("Exact diode state transition unresolved")
    lines=["BMC113 forced ABS_DIF branch",f"Vin in 0 {x}","Rin in m 100k","Rfb m half 100k",
        "Grect 0 ri 0 m 1",f"Rgain ri 0 {A}","Erect raw 0 ri 0 1",
        "Rhalf half s 100k","Rdirect in s 200k","Rmixfb amp s 100k",
        "Gsum 0 si 0 s 1",f"Rsum si 0 {A}","Esum amp 0 si 0 1","Rout amp out 1k",f"Rload out 0 {l}"]
    lines.append(f"Von raw m {d}"if x<0 else f"Von half raw {d}")
    return lines+[".op",".end"]
def measure():
    rows=[]
    for x,d,l in itertools.product(VALUE,DROPS,LOADS):
        w=reference(x,d,l);g=spice(deck(x,d,l),PROBES);err=max(abs(a-b)for a,b in zip(g,w))
        rows.append({"imposed_difference_v":x,"imposed_diode_drop_v":d,"load_ohm":l,"actual":g,"expected":w,
            "error_v_or_a":err,"numeric_pass":err<=LIMIT and g[-1]>=0,
            "ideal_half_absolute_v":abs(x)/2,"ideal_half_error_v":abs(g[4]-abs(x)/2),
            "prose_unity_absolute_error_v":abs(g[4]-abs(x)),"necessary_12V_rail_refusal":max(abs(g[1]),abs(g[4]))>=12})
    ties=0
    for d,l in itertools.product(DROPS,LOADS):
        try:deck(0,d,l)
        except ValueError:ties+=1
    return {"scope":"BMC113_literal_ABS_DIF_forced_diode_states_not_actual_1N4148",
        "rows":rows,"passes":sum(q["numeric_pass"]for q in rows),"limit_v_or_a":LIMIT,
        "exact_tie_refusals":ties,"ideal_literal_gain":.5,"source_prose_gain":1.,
        "actual_diode_transfer_and_device_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
