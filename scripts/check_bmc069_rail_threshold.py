"""Source rail filters and shared rise/fall threshold divider bounds."""
import itertools
import json
import math
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.spice_decks import ac_responses
FREQS=(20,100,1000,5000,10000,20000,100000,1000000)
CAP=10e-6+1e-8
LOADS=(None,1000.,10000.)
LIMIT=1e-10
def ref(hz,load,receiver):
    bottom=1000 if receiver is None else 1/(1/1000+1/receiver)
    divider=100000+bottom
    rail=1/(1+10*(1/divider+(0 if load is None else 1/load))+10*2j*math.pi*hz*CAP)
    return [rail,rail*bottom/divider]
def deck(side,loads,rx):
    d=[".netlist",f"Vp ep 0 DC 12 AC {int(side==0)}",f"Vn en 0 DC -12 AC {int(side==1)}"]
    for node,source,threshold,l,r in zip(("vp","vn"),("ep","en"),("thp","thn"),loads,rx):
        d.extend([f"Rfilter{node} {source} {node} 10",f"Cbulk{node} {node} 0 10u",f"Cdec{node} {node} 0 10n",f"Rtop{node} {node} {threshold} 100k",f"Rbottom{node} {threshold} 0 1k"])
        if l is not None:d.append(f"Rload{node} {node} 0 {l}")
        if r is not None:d.append(f"Rrx{node} {threshold} 0 {r}")
    return "\n".join(d+[".end",""])
def measure():
    cases=list(itertools.product((0,1),itertools.product(LOADS,repeat=2),((None,None),(100000.,1000000.),(1000000.,100000.))))
    data=ac_responses({str(i):deck(*p)for i,p in enumerate(cases)},FREQS,probes=("vp","vn","thp","thn"))
    rows=[]
    for i,(side,loads,rx)in enumerate(cases):
        for hz,a in zip(FREQS,data[str(i)]):
            expected=ref(hz,loads[side],rx[side])
            got=[a[side],a[side+2]]
            other=max(abs(a[1-side]),abs(a[3-side]))
            err=max(other,*(abs(p-q)for p,q in zip(got,expected)))
            rows.append({"driven_side":side,"rail_loads_ohm":loads,"threshold_receiver_ohm":rx,"hz":hz,"actual":[[z.real,z.imag]for z in got],"opposite_abs":other,"error":err,"numeric_pass":err<=LIMIT})
    return {"scope":"BMC069_source_rail_filter_and_shared_rise_fall_threshold_receiver_boundary","rows":rows,"passes":sum(r["numeric_pass"]for r in rows),"limit":LIMIT,"actual_TL074_supply_current_bias_ground_capacitor_ESR_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
