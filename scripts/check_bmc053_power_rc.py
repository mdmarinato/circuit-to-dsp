"""Schematic supply filter and bounded unresolved BOM bypass populations."""
import itertools
import json
import math
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.spice_decks import ac_responses
PRIOR=ROOT/"database/source-revision-audits/bmc053-visible-connectivity-930.json"
POPS=((4,4),(2,4),(3,3),(4,2))
FREQS=(20,100,1000,5000,10000,20000,40000,100000,1000000)
LIMIT=1e-10
RAILS=(12.,15.)
LOADS=(None,1000.,10000.)
def deck(pop,rail,side,load):
    lines=[".netlist",f"Vpositive ep 0 DC {rail} AC {int(side==0)}",f"Vnegative en 0 DC {-rail} AC {int(side==1)}",
           "Rpositive ep vp 10","Rnegative en vn 10","Cpositive vp 0 10u","Cnegative 0 vn 10u"]
    for tag,railnode,count in zip(("p","n"),("vp","vn"),pop):
        for j in range(count):lines.append(f"Cb{tag}{j} {railnode} 0 .01u")
        if load is not None:lines.append(f"Rl{tag} {railnode} 0 {load}")
    return "\n".join([*lines,".end",""])
def measure():
    raw=PRIOR.read_bytes()
    vis=json.loads(raw)
    assert vis["capacitor_population"][str(1e-8)]==8
    cases=list(itertools.product(POPS,RAILS,(0,1),LOADS))
    got=ac_responses({str(i):deck(*c)for i,c in enumerate(cases)},FREQS,probes=("vp","vn"))
    rows=[]
    for i,(pop,rail,side,load)in enumerate(cases):
        for f,a in zip(FREQS,got[str(i)]):
            cap=10e-6+pop[side]*1e-8
            w=1/(1+10*(0 if load is None else 1/load)+10*2j*math.pi*f*cap)
            err=max(abs(a[side]-w),abs(a[1-side]))
            rows.append({"bypass_counts":pop,"source_scope":"schematic"if pop==(4,4)else "hypothetical_BOM_subset_not_installed_evidence",
                         "forced_rail_v":rail,"driven_rail":side,"imposed_resistive_rail_load_ohm":load,"frequency_hz":f,
                         "expected":[w.real,w.imag],"actual":[a[side].real,a[side].imag],"other_rail_abs":abs(a[1-side]),
                         "max_error_v_per_v":err,"pass":err<=LIMIT})
    return {"scope":"BMC053_drawing_power_RC_and_conditional_six_of_eight_BOM_subset_bounds",
            "source_receipt_sha256":sha256(raw).hexdigest(),"rows":rows,"passes":sum(q["pass"]for q in rows),
            "limit_v_per_v":LIMIT,"BOM_installed_locations_resolved":False,
            "actual_dynamic_package_power_and_ground_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
