"""Conditional BMC053 output balance, imposed buffered lane voltages."""
import itertools
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_level_dc import spice,A,LIMIT
DRIVES=((1.,0.),(0.,1.),(1.,1.),(-.7,1.3),(1.4,-.6))
FRACTIONS=(0.,.25,.5,.75,1.)
LOADS=((10000,10000,10000),(100000,47000,33000),(4700,6800,2200))
PROBES=("inv","sumout","final","po","no","four")
def reference(p,n,f,loads):
    inv=-A/(A+2)*n
    rp=47000+100000*(1-f);rn=47000+100000*f
    s=-A*(p/rp+inv/rn)/(1/rp+1/rn+(A+1)/100000)
    final=-A/(A+2)*s
    return [inv,s,final,*[v*l/(l+1000)for v,l in zip((p,n,final),loads)]]
def deck(p,n,f,loads):
    rp=47000+100000*(1-f);rn=47000+100000*f
    lines=["BMC053 imposed buffered lane voltages",f"Vp bp 0 {p}",f"Vn bn 0 {n}","Ri bn im 100k","Rf inv im 100k",
           f"Ei inv 0 0 im {A}",f"Rp bp sm {rp}",f"Rn inv sm {rn}","Rs sumout sm 100k",f"Es sumout 0 0 sm {A}",
           "Rfi sumout fm 100k","Rff final fm 100k",f"Ef final 0 0 fm {A}"]
    for tag,out,drive,load in zip(("p","n","f"),("po","no","four"),("bp","bn","final"),loads):
        lines += [f"Rser{tag} {drive} {out} 1k",f"Rload{tag} {out} 0 {load}"]
    return lines+[".op",".end"]
def measure():
    rows=[]
    for (p,n),f,loads in itertools.product(DRIVES,FRACTIONS,LOADS):
        expected=reference(p,n,f,loads);actual=spice(deck(p,n,f,loads),PROBES)
        err=max(abs(a-b)for a,b in zip(expected,actual))
        rows.append({"forced_buffered_lanes_v":[p,n],"balance_electrical_fraction":f,"output_loads_ohm":loads,
                     "expected_v":expected,"actual_v":actual,"max_error_v":err,"pass":err<=LIMIT})
    return {"scope":"BMC053_output_balance_with_independent_imposed_buffered_lanes",
            "rows":rows,"passes":sum(q["pass"]for q in rows),"limit_v":LIMIT,
            "actual_OTA_TL074_output_drive_and_balance_calibration_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
