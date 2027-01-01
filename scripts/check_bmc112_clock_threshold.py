"""Literal clock input divider and conditional static comparator decision."""
import itertools
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_level_dc import spice
LIMIT=1e-9
def reference(rail,val,rs):
    clock=val*100000/(100000+rs)
    threshold=rail/101
    return [clock,threshold]
def deck(rail,val,rs):
    lines=["BMC112 clock input and threshold",f"Vp vp 0 {rail}","Rth vp thresh 100k","Rg thresh 0 1k"]
    if rs:lines.extend([f"Vin source 0 {val}",f"Rsrc source clk {rs}"])
    else:lines.append(f"Vin clk 0 {val}")
    return lines+["Rpull clk 0 100k",".op",".end"]
def measure():
    rows=[]
    for rail,val,rs in itertools.product((12.,15.),(-1.,0.,.1,.12,.15,1.,5.),(0.,1000.,10000.)):
        w=reference(rail,val,rs);g=spice(deck(rail,val,rs),("clk","thresh"))
        err=max(abs(a-b)for a,b in zip(w,g))
        rows.append({"forced_rail_v":rail,"source_v":val,"source_series_ohm":rs,"actual_v":g,"expected_v":w,
            "numeric_pass":err<=LIMIT,"error_v":err,"ideal_inverting_output_high":g[0]<g[1],
            "input_over_threshold_margin_v":g[0]-g[1]})
    return {"scope":"BMC112_clock_passive_input_and_threshold_conditional_static_comparator",
        "rows":rows,"passes":sum(q["numeric_pass"]for q in rows),"limit_v":LIMIT,
        "actual_TL062_clock_recognition_and_CMOS_timing_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
