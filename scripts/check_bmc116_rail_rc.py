"""Source positive/negative filters under explicitly asymmetric forced loads."""
import itertools
import json
import math
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.spice_decks import ac_responses
FREQS=(20,100,1000,5000,10000,20000,40000,100000,1000000)
LOADS=(None,1000.,10000.)
CAP=10e-6+1e-8
LIMIT=1e-10
def ref(hz,load):
    return 1/(1+10*(0 if load is None else 1/load)+10*2j*math.pi*hz*CAP)
def deck(rail,side,loads):
    lines=[".netlist",f"Vp ep 0 DC {rail} AC {int(side==0)}",f"Vn en 0 DC {-rail} AC {int(side==1)}",
        "Rp ep vp 10","Rn en vn 10","Cbp vp 0 10u","Cbn vn 0 10u","Csp vp 0 10n","Csn vn 0 10n"]
    for node,l in zip(("vp","vn"),loads):
        if l is not None:lines.append(f"Rload{node} {node} 0 {l}")
    return "\n".join(lines+[".end",""])
def measure():
    cases=list(itertools.product((12.,15.),(0,1),itertools.product(LOADS,repeat=2)))
    data=ac_responses({str(i):deck(*p)for i,p in enumerate(cases)},FREQS,probes=("vp","vn"))
    rows=[]
    for i,(rail,side,loads)in enumerate(cases):
        for hz,a in zip(FREQS,data[str(i)]):
            w=ref(hz,loads[side]);err=max(abs(a[side]-w),abs(a[1-side]))
            rows.append({"forced_rail_v":rail,"driven_side":side,"imposed_loads_ohm":loads,"hz":hz,
                         "actual":[a[side].real,a[side].imag],"expected":[w.real,w.imag],"opposite_abs":abs(a[1-side]),"error":err,"numeric_pass":err<=LIMIT})
    return {"scope":"BMC116_two_source_rail_filters_asymmetric_imposed_resistive_loads",
       "rows":rows,"passes":sum(q["numeric_pass"]for q in rows),"limit_v_per_v":LIMIT,
       "cap_per_rail_f":CAP,"actual_regulator_input_current_device_supply_ESR_and_ground_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
