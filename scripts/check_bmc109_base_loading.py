"""Original input divider under explicit imposed transistor base currents."""
import itertools
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_level_dc import spice
LIMIT=1e-9
def reference(v,rs,i):
    r=100000+rs
    return v*470/(r+470)-i*(470*r/(470+r))
def deck(v,rs,i):
    return ["BMC109 input divider with imposed base current",f"Vin in 0 {v}",f"Rin in base {100000+rs}",
        "Rsh base 0 470",f"Ibase base 0 {i}",".op",".end"]
def measure():
    rows=[]
    for v,rs,i in itertools.product((-5.,-1.,0.,1.,5.),(0.,1000.,10000.),(0.,1e-6,5e-6,10e-6,20e-6)):
        w=reference(v,rs,i);a=spice(deck(v,rs,i),("base",))[0]
        rows.append({"source_v":v,"source_series_ohm":rs,"imposed_base_current_a":i,"expected_base_v":w,
            "actual_base_v":a,"shift_from_unloaded_v":a-reference(v,rs,0),"error_v":abs(w-a),"numeric_pass":abs(w-a)<=LIMIT})
    return {"scope":"BMC109_original_input_divider_imposed_base_current_no_fitted_transistor",
        "rows":rows,"passes":sum(q["numeric_pass"]for q in rows),"limit_v":LIMIT,
        "actual_transistor_base_current_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
