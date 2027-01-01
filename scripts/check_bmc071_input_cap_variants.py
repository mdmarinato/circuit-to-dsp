"""Four input RC paths under both original capacitor populations."""
import itertools
import json
import math
import sys
from hashlib import sha256
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.spice_decks import diode_probes
RATE=48000
FRAMES=2048
R=100000.
LIMIT=3e-5
def signals(offset):
    a=np.zeros((FRAMES,4))
    for n,start in enumerate((1,1+offset,300+offset,300)):
        a[start:start+480,n]=5.
    return a
def ref(x,rs,c):
    tau=(R+rs)*c;dt=1/RATE;k=-math.expm1(-dt/tau);cap=np.zeros(4);out=np.zeros_like(x)
    for j in range(1,len(x)):
        slope=(x[j]-x[j-1])/dt
        cap=(1-k)*cap+k*x[j-1]+slope*(dt-tau*k)
        out[j]=(x[j]-cap)*R/(R+rs)
    return out
def deck(x,rs,c):
    d=[".netlist","Vp vp 0 DC 12","Rtop vp th 100k","Rbottom th 0 1k"]
    for j in range(4):
        n="in" if j==0 else f"drive{j}"
        if j:
            d.append(f"Vdrive{j} {n} 0 PWL(")
            d.extend(f"+ {i/RATE:.16g} {v:.16g}"for i,v in enumerate(x[:,j]));d.append("+ )")
        node=n
        if rs:
            node=f"pad{j}";d.append(f"Rsrc{j} {n} {node} {rs}")
        d.extend([f"Cedge{j} {node} edge{j} {c:.17g}",f"Rshunt{j} edge{j} 0 100k"])
    return "\n".join(d+[".end",""])
def measure():
    rows=[]
    for c,offset,rs in itertools.product((1e-8,1e-7),(0,48,240,960),(0.,1000.,10000.)):
        x=signals(offset);w=ref(x,rs,c)
        _,_,g=diode_probes(deck(x,rs,c),x[:,0],RATE,("edge0","edge1","edge2","edge3","th"),sweep=False)
        a=np.column_stack([g[f"edge{j}"]for j in range(4)]);e=float(np.max(abs(a-w)))
        high=a>g["th"][:,None]
        overlap=[int(np.count_nonzero(high[:,0]&high[:,1])),int(np.count_nonzero(high[:,2]&high[:,3]))]
        rows.append({"source_cap_f":c,"input_offset_samples":offset,"source_ohm_each":rs,"max_error_v":e,"numeric_pass":e<=LIMIT,
                     "above_threshold_samples":[int(np.count_nonzero(high[:,j]))for j in range(4)],
                     "simultaneous_set_reset_threshold_samples":overlap,"trace_sha256":sha256(a.astype("<f8").tobytes()).hexdigest()})
    return {"scope":"BMC071_four_original_input_RC_paths_two_conflicting_ceramic_values",
            "rows":rows,"passes":sum(q["numeric_pass"]for q in rows),"limit_v":LIMIT,"rate_hz":RATE,"frames_per_case":FRAMES,
            "overlap_samples_by_cap":{str(c):sum(sum(q["simultaneous_set_reset_threshold_samples"])for q in rows if q["source_cap_f"]==c)for c in (1e-8,1e-7)},
            "actual_fitted_population_NOR_metastability_and_comparator_timing_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
