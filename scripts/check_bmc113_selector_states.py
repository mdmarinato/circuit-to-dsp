"""Conditional HIGH/LOW winning branches with required diode current direction."""
import itertools
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_level_dc import spice
A=100000.
LIMIT=1e-8
PAIR=((-8.,-5.),(-5.,-8.),(-5.,5.),(5.,-5.),(2.,5.),(5.,2.))
LOADS=(10000.,100000.)
DROPS=(0.,.5,.8)
PROBES=("node","raw","out","i(von)")
def reference(a,b,kind,d,load):
    high=kind=="HIGH";v=max(a,b)if high else min(a,b)
    h=(A*v-d if high else A*v+d)/(A+1)
    raw=h+d if high else h-d
    out=h*load/(1000+load)
    current=(h+12)/100000+h/(1000+load)if high else (12-h)/100000-h/(1000+load)
    return [h,raw,out,current]
def deck(a,b,kind,d,load):
    if a==b:raise ValueError("Equal inputs do not determine a unique conducting branch")
    high=kind=="HIGH";v=max(a,b)if high else min(a,b)
    lines=["BMC113 isolated winning selector branch",f"Vwinning win 0 {v}",f"Vrail rail 0 {-12 if high else 12}",
        "Rpull node rail 100k","Rseries node out 1k",f"Rload out 0 {load}",
        "Gamp 0 internal win node 1",f"Rgain internal 0 {A}","Eraw raw 0 internal 0 1"]
    lines.append(f"Von raw node {d}"if high else f"Von node raw {d}")
    return lines+[".op",".end"]
def measure():
    rows=[]
    for (a,b),kind,d,l in itertools.product(PAIR,("HIGH","LOW"),DROPS,LOADS):
        w=reference(a,b,kind,d,l);g=spice(deck(a,b,kind,d,l),PROBES);err=max(abs(x-y)for x,y in zip(g,w))
        rows.append({"input_v":[a,b],"selector":kind,"imposed_drop_v":d,"load_ohm":l,"actual":g,"expected":w,
            "error_v_or_a":err,"numeric_pass":err<=LIMIT,"forward_current_condition":g[-1]>=0,
            "necessary_rail_refusal":abs(g[1])>=12})
    ties=0
    for kind,d,l in itertools.product(("HIGH","LOW"),DROPS,LOADS):
        try:deck(0,0,kind,d,l)
        except ValueError:ties+=1
    return {"scope":"BMC113_conditional_selector_single_winning_diode_branch_loser_not_modeled",
        "rows":rows,"passes":sum(q["numeric_pass"]for q in rows),"limit_v_or_a":LIMIT,
        "reverse_required_current_refusals":sum(not q["forward_current_condition"]for q in rows),
        "exact_tie_branch_refusals":ties,"actual_loser_overload_and_diode_states_qualified":False,
        "whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
