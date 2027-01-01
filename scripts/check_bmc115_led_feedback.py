"""Conditional open-loop nonlinear feedback with two opposed series LED pairs."""
import itertools
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc115_resonance_switch import source,deck as ac_deck
from scripts.check_bmc054_level_dc import spice
LIMIT=1e-6
def reference(route,drives,f,vf,r):
    iw=source(drives[0],f[0],220,True)
    xw=source(drives[1],f[1],1000,route!="open")
    first=-iw-(xw if route=="SC"else 0)
    current=(first+(xw if route=="SA"else 0))/100000
    u=abs(current);threshold=2*vf
    if u*220000<=threshold:amp=u*220000
    else:amp=(u+threshold/r)/(1/220000+1/r)
    second=-amp if current>0 else amp
    return [iw,xw,first,second]
def deck(route,drives,f,vf,r):
    lines=ac_deck(route,drives,f,10000.).splitlines()
    lines[0]="BMC115 conditional two-LED feedback threshold"
    lines=[f"Visrc isrc 0 {drives[0]}"if line.startswith("Vi ")else f"Vxsrc xsrc 0 {drives[1]}"if line.startswith("Vx ")else line for line in lines]
    lines=[line for line in lines if line!=".end"]
    threshold=2*vf
    lines += [f"Bled second nm2 I=max((v(second,nm2)-{threshold})/{r},0)-max((-v(second,nm2)-{threshold})/{r},0)",".op",".end"]
    return lines
def measure():
    rows=[]
    for route,d,f,(vf,r)in itertools.product(("SA","SC","open"),((5.,0.),(0.,5.),(5.,-5.),(-5.,-5.),(0.,0.)),((0.,0.),(.5,.5),(1.,1.)),((1.6,50.),(2.,100.))):
        w=reference(route,d,f,vf,r);a=spice(deck(route,d,f,vf,r),("iw","xw","first","second"))
        err=max(abs(x-y)for x,y in zip(w,a))
        rows.append({"switch_route":route,"forced_drives_v":d,"electrical_fractions":f,"generic_per_LED_forward_v":vf,"generic_pair_series_ohm":r,
                     "expected_v":w,"actual_v":a,"error_v":err,"numeric_pass":err<=LIMIT,
                     "feedback_pair_conducting":abs(w[3])>2*vf,"nominal_12v_first_stage_refusal":abs(w[2])>=12})
    return {"scope":"BMC115_open_loop_generic_two_series_LED_pairs_conditional_DC","rows":rows,
        "passes":sum(q["numeric_pass"]for q in rows),"limit_v":LIMIT,"conducting_cases":sum(q["feedback_pair_conducting"]for q in rows),
        "actual_LED_current_law_and_opamp_recovery_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
