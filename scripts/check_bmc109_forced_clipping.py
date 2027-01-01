"""Explicit static LED state candidates in the source two-resistor clip network."""
import itertools
import json
import math
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_level_dc import spice
from scripts.check_bmc109_output_gain import A,reference as final_reference
LIMIT=1e-8
DROPS=(1.6,2.,2.2)
DRIVES=(-10.,-5.,-2.,-1.,0.,1.,2.,5.,10.)
LOADS=(10000.,100000.)
def reference(v,d,load):
    free=v*10/11
    clip=max(-d,min(d,free))
    i=(v-clip)/22000-clip/220000
    return [clip,*final_reference(clip,load),i]
def deck(v,d,load):
    free=v*10/11
    if math.isclose(abs(free),d,rel_tol=0.,abs_tol=1e-12):raise ValueError("Exact ideal LED transition state unresolved")
    lines=["BMC109 forced LED branch",f"Vin in 0 {v}","Rser in clip 22k","Rsh clip 0 220k"]
    if abs(free)>d:lines.append(f"Vclamp clip 0 {d if free>0 else -d}")
    lines+=["Rground minus 0 100k","Rfb amp minus 220k","Gamp 0 internal clip minus 1",
        f"Ramp internal 0 {A}","Eamp amp 0 internal 0 1","Rout amp out 1k",f"Rload out 0 {load}",".op",".end"]
    return lines
def measure():
    rows=[]
    for v,d,load in itertools.product(DRIVES,DROPS,LOADS):
        free=v*10/11;w=reference(v,d,load);a=spice(deck(v,d,load),("clip","minus","amp","out"))
        i=(v-a[0])/22000-a[0]/220000
        a.append(i);err=max(abs(x-y)for x,y in zip(a,w))
        rows.append({"imposed_drive_v":v,"imposed_LED_drop_v":d,"load_ohm":load,"expected":w,"actual":a,
            "branch":"positive"if free>d else "negative"if free<-d else "open","error_v_or_a":err,"numeric_pass":err<=LIMIT,
            "above_nominal_5v":abs(a[3])>5})
    ties=0
    for d,sign in itertools.product(DROPS,(-1,1)):
        try:deck(sign*d*11/10,d,LOADS[0])
        except ValueError:ties+=1
    return {"scope":"BMC109_forced_opposing_LED_states_and_literal_output_gain_not_LED_IV",
        "rows":rows,"passes":sum(q["numeric_pass"]for q in rows),"limit_v_or_a":LIMIT,
        "above_nominal_5v_count":sum(q["above_nominal_5v"]for q in rows),
        "exact_transition_state_refusals":ties,"actual_LED_iv_and_physical_swing_qualified":False,
        "whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
