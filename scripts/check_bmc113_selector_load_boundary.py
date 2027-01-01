"""Load-dependent necessary current limit for single forced selector states."""
import itertools
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc113_selector_states import A,reference,deck,PROBES,spice,LIMIT
def threshold(winner,kind,d):
    h=(A*winner-d if kind=="HIGH"else A*winner+d)/(A+1)
    magnitude=abs(h)
    if magnitude>=12:raise ValueError("Rail boundary outside passive load formula")
    return 100000*magnitude/(12-magnitude)-1000
def measure():
    rows=[]
    for mag,kind,d,side in itertools.product((2.,5.,8.),("HIGH","LOW"),(.5,.8),(.99,1.01)):
        v=-mag if kind=="HIGH"else mag
        a=v;b=v-1 if kind=="HIGH"else v+1
        l0=threshold(v,kind,d);l=l0*side
        w=reference(a,b,kind,d,l);g=spice(deck(a,b,kind,d,l),PROBES)
        err=max(abs(x-y)for x,y in zip(g,w))
        rows.append({"input_v":[a,b],"selector":kind,"imposed_drop_v":d,"zero_current_load_ohm":l0,
            "load_factor":side,"load_ohm":l,"actual":g,"expected":w,"error_v_or_a":err,
            "numeric_pass":err<=LIMIT,"correct_current_side":(g[-1]>0)==(side>1),
            "forward_current_condition":g[-1]>0})
    return {"scope":"BMC113_conditional_selector_zero_current_load_boundary",
        "rows":rows,"numeric_passes":sum(q["numeric_pass"]for q in rows),"side_passes":sum(q["correct_current_side"]for q in rows),
        "below_boundary_refusals":sum(not q["forward_current_condition"]for q in rows),
        "previous_reverse_current_refusals_retained":12,"actual_load_qualification_and_switching_qualified":False,
        "whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
