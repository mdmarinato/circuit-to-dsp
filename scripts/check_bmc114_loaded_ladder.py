"""BMC114 five coupled diode clip nodes with generic conditional diode laws."""
import itertools
import json
import sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_level_dc import spice
LIMIT=1e-6
NODES=("p2","p1","n1","n2","b2","b1","b0","bm1","bm2")
BANDS=(("p2","pf","b2"),("p1","p2","b1"),("n1","p1","b0"),("n2","n1","bm1"),("nf","n2","bm2"))
DIODES=tuple(q for lo,hi,b in BANDS for q in ((b,hi),(lo,b)))
RESISTORS=(("pf","p2",100000.),("p2","p1",100000.),("p1","0",100000.),
           ("0","n1",100000.),("n1","n2",100000.),("n2","nf",100000.))+tuple(("input",b,10000.)for _,_,b in BANDS)
def reference(br,x,vf,rd):
    fixed={"pf":br,"nf":-br,"0":0.,"input":x}
    index={n:i for i,n in enumerate(NODES)}
    def add(n,m,g,offset,mat,rhs):
        # branch current from n to m = g*(v(n)-v(m)-offset).
        for a,b,sign in ((n,m,1),(m,n,-1)):
            if a not in index:continue
            i=index[a];mat[i,i]+=g
            if b in index:mat[i,index[b]]-=g
            else:rhs[i]+=g*fixed[b]
            rhs[i]+=sign*g*offset
    base=np.zeros((len(NODES),len(NODES)));rhs=np.zeros(len(NODES))
    for n,m,r in RESISTORS:add(n,m,1/r,0,base,rhs)
    def solve(mask):
        a=base.copy();b=rhs.copy()
        for on,(n,m) in zip(mask,DIODES):
            if on:add(n,m,1/rd,vf,a,b)
        v=np.linalg.solve(a,b)
        volts=fixed|dict(zip(NODES,v))
        diff=[volts[n]-volts[m]-vf for n,m in DIODES]
        return v,diff
    mask=(False,)*len(DIODES);seen=set()
    while mask not in seen:
        seen.add(mask);v,d=solve(mask)
        if all(q>=-1e-8 if on else q<=1e-8 for on,q in zip(mask,d)):return v.tolist(),[float(max(q/rd,0.))for q in d]
        mask=tuple(q>0 for q in d)
    for mask in itertools.product((False,True),repeat=len(DIODES)):
        v,d=solve(mask)
        if all(q>=-1e-8 if on else q<=1e-8 for on,q in zip(mask,d)):return v.tolist(),[float(max(q/rd,0.))for q in d]
    raise ValueError("No consistent conditional branch state")
def deck(br,x,vf,rd):
    lines=["BMC114 generic memoryless clipped band ladder",f"Vpf pf 0 {br}",f"Vnf nf 0 {-br}",f"Vinput input 0 {x}"]
    lines += [f"R{i} {n} {m} {r}"for i,(n,m,r)in enumerate(RESISTORS)]
    lines += [f"B{i} {n} {m} I=max((v({n},{m})-{vf})/{rd},0)"for i,(n,m)in enumerate(DIODES)]
    return lines+[".op",".end"]
def measure():
    rows=[]
    for br,x,(vf,rd) in itertools.product((1.,3.),(-6.,-4.,-3.,-2.,-1.,0.,1.,2.,3.,4.,6.),((.2,20.),(.35,100.))):
        w,i=reference(br,x,vf,rd)
        result={"forced_break_v":br,"imposed_input_v":x,"generic_forward_v":vf,"generic_series_ohm":rd,
                "expected_v":w,"expected_diode_current_a":i}
        try:a=spice(deck(br,x,vf,rd),NODES)
        except Exception as e:
            result.update({"actual_v":None,"numeric_pass":False,"error_v":None,"refusal":type(e).__name__})
        else:
            err=max(abs(p-q)for p,q in zip(w,a));result.update({"actual_v":a,"numeric_pass":err<=LIMIT,"error_v":err,"refusal":None})
        result["loaded_ladder_ordered"]=br>=w[0]>=w[1]>=0>=w[2]>=w[3]>=-br
        rows.append(result)
    return {"scope":"BMC114_coupled_five_band_ladder_with_generic_piecewise_linear_diode_laws",
        "node_order":NODES,"diode_directions":DIODES,"rows":rows,"passes":sum(q["numeric_pass"]for q in rows),
        "limit_v":LIMIT,"unordered_loaded_ladders":sum(not q["loaded_ladder_ordered"]for q in rows),
        "actual_1N60P_diode_law_and_TL074_drives_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
