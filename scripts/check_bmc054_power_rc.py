"""Literal stock supply RC network conditional no shared-device coupling."""
import itertools
import json
import math
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.spice_decks import ac_responses
PRIOR=ROOT/"database/source-revision-audits/bmc054-visible-connectivity-910.json"
PRIOR_SHA="9d9b539d105b405cd6ae79b5559159e12790dc19aaf81629f8e6969394e71e88"
FREQS=(20,100,1000,5000,10000,20000,40000,100000,1000000)
LIMIT=1e-10
CAP=10e-6+2*1e-8
RAILS=(12.,15.)
LOADS=(None,1000.,10000.)
def deck(rail,side,load):
    lines=[".netlist",f"Vpositive ep 0 DC {rail} AC {int(side==0)}",f"Vnegative en 0 DC {-rail} AC {int(side==1)}",
           "Rpositive ep vp 10","Rnegative en vn 10","Cpositive vp 0 10u","Cnegative 0 vn 10u"]
    for j in (1,2):lines += [f"Cbp{j} vp 0 .01u",f"Cbn{j} vn 0 .01u"]
    if load is not None:lines += [f"RloadP vp 0 {load}",f"RloadN vn 0 {load}"]
    return "\n".join([*lines,".end",""])
def measure():
    raw=PRIOR.read_bytes()
    if sha256(raw).hexdigest()!=PRIOR_SHA:raise ValueError("Visible source receipt changed")
    cases=list(itertools.product(RAILS,(0,1),LOADS))
    got=ac_responses({str(i):deck(*c)for i,c in enumerate(cases)},FREQS,probes=("vp","vn"))
    rows=[]
    for i,(rail,side,load)in enumerate(cases):
        for f,a in zip(FREQS,got[str(i)]):
            w=1/(1+10*(0 if load is None else 1/load)+10*2j*math.pi*f*CAP)
            err=max(abs(a[side]-w),abs(a[1-side]))
            rows.append({"forced_rail_v":rail,"driven_rail":side,"imposed_resistive_rail_load_ohm":load,"frequency_hz":f,
                         "expected":[w.real,w.imag],"actual":[a[side].real,a[side].imag],"other_rail_abs":abs(a[1-side]),
                         "max_error_v_per_v":err,"pass":err<=LIMIT})
    return {"scope":"BMC054_original_supply_RC_conditional_imposed_resistive_loads_and_independent_rails",
            "source_receipt_sha256":PRIOR_SHA,"rows":rows,"passes":sum(q["pass"]for q in rows),
            "limit_v_per_v":LIMIT,"per_rail_total_ideal_cap_f":CAP,"actual_dynamic_package_power_and_ground_qualified":False,
            "whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
