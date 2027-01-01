"""Both source bypass values separately; independent forced rail loads."""
import itertools
import json
import math
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.spice_decks import ac_responses
FREQS=(20,100,1000,5000,10000,20000,40000,100000,1000000)
LIMIT=1e-10
BYPASS=(("schematic_prose",1e-8),("BOM",1e-7))
LOADS=(None,1000.,10000.)
RAILS=(12.,15.)
def deck(rail,side,cap,load):
    lines=[".netlist",f"Vpositive ep 0 DC {rail} AC {int(side==0)}",f"Vnegative en 0 DC {-rail} AC {int(side==1)}",
           "Rpositive ep vp 10","Rnegative en vn 10","Cpositive vp 0 10u","Cnegative 0 vn 10u"]
    for k,node in enumerate(("vp","vn")):
        for j in range(3):lines.append(f"Cb{k}_{j} {node} 0 {cap:.17g}")
        if load is not None:lines.append(f"Rl{k} {node} 0 {load}")
    return "\n".join(lines+[".end",""])
def measure():
    raw=(ROOT/"database/source-revision-audits/bmc059-intake-949.json").read_bytes()
    con=(ROOT/"database/source-revision-audits/bmc059-visible-connectivity-950.json").read_bytes()
    assert json.loads(raw)["bypass_discrepancy"]=={"schematic_prose_f":1e-8,"BOM_f":1e-7,"visible_count":6,"actual_fitted_f":None}
    assert json.loads(con)["capacitor_population"]=={"bulk_10u":2,"unmarked_bypass":6}
    cases=list(itertools.product(RAILS,(0,1),BYPASS,LOADS))
    got=ac_responses({str(i):deck(rail,side,cap,load)for i,(rail,side,(_,cap),load)in enumerate(cases)},FREQS,probes=("vp","vn"))
    rows=[]
    for i,(rail,side,(branch,cap),load)in enumerate(cases):
        for f,a in zip(FREQS,got[str(i)]):
            w=1/(1+10*(0 if load is None else 1/load)+10*2j*math.pi*f*(1e-5+3*cap))
            err=max(abs(a[side]-w),abs(a[1-side]))
            rows.append({"forced_rail_v":rail,"driven_rail":side,"source_alternative":branch,"bypass_f":cap,
                         "imposed_rail_load_ohm":load,"frequency_hz":f,"expected":[w.real,w.imag],
                         "actual":[a[side].real,a[side].imag],"other_rail_abs":abs(a[1-side]),"max_error_v_per_v":err,"pass":err<=LIMIT})
    return {"scope":"BMC059_conditional_supply_RC_with_two_unresolved_source_bypass_values",
            "intake_sha256":sha256(raw).hexdigest(),"connectivity_sha256":sha256(con).hexdigest(),
            "rows":rows,"passes":sum(q["pass"]for q in rows),"limit_v_per_v":LIMIT,
            "actual_bypass_f":None,"actual_package_dynamic_supply_and_ground_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
