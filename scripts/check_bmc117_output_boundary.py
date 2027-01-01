"""Forced comparator output levels and terminal loading on original divider/follower."""
import itertools
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_level_dc import spice
A=1e9
LIMIT=1e-8
def ref(raw,inp,load):
    bottom=100000 if inp is None else 1/(1/100000+1/inp)
    divided=raw*bottom/(120000+bottom)
    buffered=divided*A/(1+A)
    return [divided,buffered,buffered*load/(1000+load)]
def deck(raw,inp,load):
    d=["BMC117 forced comparator output and loaded source terminal",f"Vraw raw 0 {raw}",
       "Rtop raw divider 120k","Rbottom divider 0 100k",
       "Gamp 0 ni divider buffer 1","Ramp ni 0 1e9","Ebuf buffer 0 ni 0 1","Rout buffer out 1k",f"Rload out 0 {load}"]
    if inp is not None:d.append(f"Rreceiver divider 0 {inp}")
    return d+[".op",".end"]
def measure():
    rows=[]
    for v,i,l in itertools.product((-12.,-11.,-10.,0.,10.,11.,12.),(None,1000000.),(1000.,10000.,100000.)):
        w=ref(v,i,l);a=spice(deck(v,i,l),("divider","buffer","out"));e=max(abs(p-q)for p,q in zip(w,a))
        rows.append({"forced_comparator_output_v":v,"imposed_buffer_input_ohm":i,"imposed_output_load_ohm":l,"actual_v":a,"expected_v":w,
                     "error_v":e,"numeric_pass":e<=LIMIT,"outside_author_nominal_5v":abs(a[-1])>5})
    return {"scope":"BMC117_source_output_divider_and_loaded_follower_forced_comparator_levels",
           "rows":rows,"passes":sum(q["numeric_pass"]for q in rows),"limit_v":LIMIT,
           "nominal_output_refusals":sum(q["outside_author_nominal_5v"]for q in rows),
           "actual_amplifier_swing_comparator_timing_and_pic_program_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
