"""Compare visible endpoint ladder against hypothetical prose reading under imposed bias currents."""
import itertools
import json
import sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_level_dc import spice,LIMIT
TOPOLOGIES=("drawing_before_outer_feeds","hypothetical_after_outer_feeds")
ENDPOINTS=((5.,-5.),(-2.,4.),(1.,1.))
CURRENTS=(tuple([0.]*7),tuple([1e-9]*7),tuple([-1e-9]*7),tuple(1e-7*(-1)**j for j in range(7)),tuple([0.,0.,0.,1e-6,0.,0.,0.]))
PROBES=tuple(f"th{i}"for i in range(7))
def branches(topology):
    edges=[("lo","th0",1000.),("hi","th6",1000.)]
    after=topology==TOPOLOGIES[1]
    for j in range(6):
        a=f"th{j}" if j or after else "lo"
        b=f"th{j+1}" if j<5 or after else "hi"
        edges.append((a,b,100000.))
    return edges
def reference(topology,endpoints,currents):
    fixed=dict(zip(("lo","hi"),endpoints));mat=np.zeros((7,7));rhs=-np.asarray(currents,dtype=float)
    for a,b,r in branches(topology):
        for node,other in ((a,b),(b,a)):
            if node not in PROBES:continue
            i=PROBES.index(node);mat[i,i]+=1/r
            if other in fixed:rhs[i]+=fixed[other]/r
            else:mat[i,PROBES.index(other)]-=1/r
    return np.linalg.solve(mat,rhs).tolist()
def deck(topology,endpoints,currents):
    lines=["BMC059 imposed comparator input currents",f"Vlo lo 0 {endpoints[0]}",f"Vhi hi 0 {endpoints[1]}"]
    for i,(a,b,r)in enumerate(branches(topology)):lines.append(f"R{i} {a} {b} {r}")
    for i,c in enumerate(currents):lines.append(f"I{i} th{i} 0 {c:.17g}")
    return lines+[".op",".end"]
def measure():
    rows=[]
    for topology,ep,currents in itertools.product(TOPOLOGIES,ENDPOINTS,CURRENTS):
        w=reference(topology,ep,currents);g=spice(deck(topology,ep,currents),PROBES)
        err=max(abs(a-b)for a,b in zip(w,g))
        rows.append({"topology":topology,"forced_endpoint_v":ep,"imposed_input_currents_a":currents,
                     "expected_v":w,"actual_v":g,"max_error_v":err,"pass":err<=LIMIT})
    return {"scope":"BMC059_ladder_load_sensitivity_drawing_and_hypothetical_prose_endpoint_reading",
            "rows":rows,"passes":sum(q["pass"]for q in rows),"limit_v":LIMIT,
            "currents_not_manufacturer_specifications":True,"actual_ladder_contact_mapping":None,
            "actual_comparator_input_current_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
