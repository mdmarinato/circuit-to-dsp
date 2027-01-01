"""Original BMC114 two independent visible rail RC networks, forced loads."""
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
RAILS=(12.,15.)
CAP=10e-6+3*1e-8
LIMIT=1e-10
def deck(rail,side,load):
    lines=[".netlist",f"Vp ep 0 DC {rail} AC {int(side==0)}",
        f"Vn en 0 DC {-rail} AC {int(side==1)}","Rp ep vp 10","Rn en vn 10",
        "CbulkP vp 0 10u","CbulkN 0 vn 10u"]
    for node in ("vp","vn"):
        for j in range(3):lines.append(f"C{node}{j} {node} 0 10n")
        if load is not None:lines.append(f"Rload{node} {node} 0 {load}")
    return "\n".join(lines+[".end",""])
def reference(f,load):
    return 1/(1+10*(0 if load is None else 1/load)+10*2j*math.pi*f*CAP)
def measure():
    cases=list(itertools.product(RAILS,(0,1),LOADS))
    data=ac_responses({str(i):deck(*p)for i,p in enumerate(cases)},FREQS,probes=("vp","vn"))
    rows=[]
    for i,(rail,side,load)in enumerate(cases):
        for f,g in zip(FREQS,data[str(i)]):
            w=reference(f,load);err=max(abs(g[side]-w),abs(g[1-side]))
            rows.append({"forced_rail_v":rail,"driven_rail":["positive","negative"][side],"imposed_load_ohm":load,
                "frequency_hz":f,"expected":[w.real,w.imag],"actual":[g[side].real,g[side].imag],
                "other_rail_abs":abs(g[1-side]),"max_error_v_per_v":err,"pass":err<=LIMIT})
    return {"scope":"BMC114_visible_rail_RC_small_signal_forced_resistive_loads",
            "drawn_bulk_f_per_rail":10e-6,"drawn_bypass_f_per_rail":[1e-8,1e-8,1e-8],
            "rows":rows,"passes":sum(q["pass"]for q in rows),"limit_v_per_v":LIMIT,
            "actual_ground_coupling_dynamic_device_load_and_ESR_qualified":False,
            "physical_connector_pinout_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
