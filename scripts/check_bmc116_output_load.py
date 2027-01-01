"""Forced PIC pad level into source buffer, output resistor and generic LED."""
import itertools
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_level_dc import spice
A=1e9
LIMIT=1e-8
def ref(v,l,vf,r):
    raw=v*A/(1+A)
    out=raw*l/(1000+l)
    led=max((raw-vf)/(10000+r),0.)
    return [raw,out,raw-10000*led,led]
def deck(v,l,vf,r):
    return ["BMC116 source output buffer forced PIC pad",f"Vpic pic 0 {v}",
        "Gamp 0 internal pic raw 1","Ramp internal 0 1e9","Eout raw 0 internal 0 1",
        "Rout raw out 1k",f"Rload out 0 {l}","Rled raw led 10k",
        f"Bled led 0 I=max((v(led)-{vf})/{r},0)",".op",".end"]
def measure():
    rows=[]
    for v,l,(vf,r)in itertools.product((0.,.6,3.8,4.3,5.),(1000.,10000.,100000.),((1.6,50.),(2.,100.))):
        w=ref(v,l,vf,r);a=spice(deck(v,l,vf,r),("raw","out","led"))
        led=(a[0]-a[2])/10000;err=max(abs(x-y)for x,y in zip(w[:3],a))
        rows.append({"forced_PIC_pad_v":v,"imposed_output_load_ohm":l,"generic_led_forward_v":vf,"generic_led_series_ohm":r,
                     "actual_v":a,"expected_v":w[:3],"actual_led_current_a":led,"expected_led_current_a":w[3],
                     "max_error_v":err,"numeric_pass":err<=LIMIT,"output_droop_v":a[0]-a[1]})
    return {"scope":"BMC116_source_buffer_and_loaded_output_under_forced_PIC_pad_and_generic_LED",
        "rows":rows,"passes":sum(q["numeric_pass"]for q in rows),"limit_v":LIMIT,
        "actual_PIC_output_drive_TL074_and_fitted_LED_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
