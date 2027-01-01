"""Original A100k input track under explicit electrical fractions and loads."""
import itertools
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_level_dc import spice
from scripts.check_super_vcas_slider_cv import segment
LIMIT=1e-8
def ref(x,f,rs,load):
    low=100000*f;high=100000*(1-f)
    effective=low if load is None else (0. if low==0 else 1/(1/low+1/load))
    total=rs+high+effective
    return [x if rs==0 else x*(high+effective)/total,x*effective/total]
def deck(x,f,rs,load):
    lines=["BMC114 input electrical track and conditional buffer input load",f"Vx x 0 {x}",
       segment("src","x","pad",rs),segment("upper","pad","wiper",100000*(1-f)),
       segment("lower","wiper","0",100000*f)]
    if load is not None:lines.append(f"Rload wiper 0 {load}")
    return lines+[".op",".end"]
def measure():
    rows=[]
    for x,f,rs,load in itertools.product((-5.,5.),(0.,.1,.5,.9,1.),(0.,1000.,10000.),(None,1000000.)):
        w=ref(x,f,rs,load);a=spice(deck(x,f,rs,load),("pad","wiper"));err=max(abs(i-j)for i,j in zip(w,a))
        rows.append({"imposed_input_v":x,"input_electrical_fraction":f,"imposed_source_ohm":rs,"imposed_buffer_input_ohm":load,
                     "actual_v":a,"expected_v":w,"error_v":err,"numeric_pass":err<=LIMIT})
    return {"scope":"BMC114_input_A100k_electrical_fraction_conditional_buffer_load",
            "rows":rows,"passes":sum(q["numeric_pass"]for q in rows),"limit_v":LIMIT,
            "actual_A_taper_shaft_curve_and_TL074_input_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
