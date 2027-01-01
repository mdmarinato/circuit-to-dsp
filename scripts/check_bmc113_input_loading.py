"""Input ground normals and source loading of the literal arithmetic branch."""
import itertools
import json
import sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc113_arithmetic_dc import A,reference as arithmetic,deck as arithmetic_deck,PROBES,spice
LIMIT=1e-8
PAIRS=((-5.,2.),(5.,-2.),(1.,1.),(-2.,-5.))
MASKS=((False,False),(False,True),(True,False),(True,True))
LOADS=(0.,1000.,10000.)
def inputs(a,b):
    n,_,d,*_=arithmetic(a,b,100000.)
    nm=-n/A;dp=a/2;dm=dp-d/A
    return np.array([(a-nm+(a-dp))/100000,(b-nm+(b-dm))/100000])
def reference(p,mask,rs):
    w=np.array([v if state else 0. for v,state in zip(p,mask)])
    resistance=np.diag([rs if state else 0. for state in mask])
    Y=np.column_stack([inputs(1.,0.),inputs(0.,1.)])
    a,b=np.linalg.solve(np.eye(2)+resistance@Y,w)
    return [a,b,*arithmetic(a,b,100000.)]
def deck(p,mask,rs):
    d=arithmetic_deck(0,0,100000.)
    lines=[d[0]]
    for name,v,state in zip(("a","b"),p,mask):
        if state and rs:lines += [f"V{name} ext{name} 0 {v}",f"Rsrc{name} ext{name} {name} {rs}"]
        else:lines.append(f"V{name} {name} 0 {v if state else 0.}")
    return lines+d[3:]
def measure():
    rows=[]
    for p,mask,rs in itertools.product(PAIRS,MASKS,LOADS):
        w=reference(p,mask,rs);g=spice(deck(p,mask,rs),("a","b",*PROBES));err=max(abs(a-b)for a,b in zip(w,g))
        rows.append({"external_source_v":p,"connected_input_mask":mask,"connected_source_series_ohm":rs,
            "expected_v":w,"actual_v":g,"error_v":err,"numeric_pass":bool(err<=LIMIT)})
    return {"scope":"BMC113_input_ground_symbol_normals_and_arithmetic_finite_source_loading",
        "rows":rows,"passes":sum(q["numeric_pass"]for q in rows),"limit_v":LIMIT,
        "physical_normal_contacts_fitted_input_impedance_and_full_six_output_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
