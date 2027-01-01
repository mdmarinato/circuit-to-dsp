"""Output divider levels for the two author supply variants, conditional raw swing."""
import itertools
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_level_dc import spice
BUILDS=((12.,2700.),(15.,3300.))
DROPS=(0.,.5,.8)
SWINGS=(.6,.8,.9,1.)
LOADS=(None,10000.,100000.)
LIMIT=1e-8
def reference(raw,d,series,load):
    shunt=1/(1/2200+(0 if load is None else 1/load))
    return max(0.,raw-d)*shunt/(series+shunt)
def deck(raw,d,series,load):
    lines=["BMC107 output divider fixed diode state",f"Vraw raw 0 {raw}","Rshunt out 0 2.2k"]
    if load is not None:lines.append(f"Rload out 0 {load}")
    if raw>d:lines.extend([f"Vdiode raw post {d}",f"Rser post out {series}"])
    return lines+[".op",".end"]
def measure():
    rows=[]
    for (rail,series),s,d,load,hi in itertools.product(BUILDS,SWINGS,DROPS,LOADS,(False,True)):
        raw=rail*s*(1 if hi else -1)
        w=reference(raw,d,series,load);a=spice(deck(raw,d,series,load),("out",))[0]
        rows.append({"rail_v":rail,"author_series_ohm":series,"forced_raw_v":raw,"imposed_drop_v":d,
            "load_ohm":load,"state_high":hi,"expected_v":w,"actual_v":a,
            "deviation_from_nominal_gate_5v":a-5 if hi else None,"max_error_v":abs(a-w),"pass":abs(a-w)<=LIMIT})
    highs=[q["actual_v"]for q in rows if q["state_high"]]
    return {"scope":"BMC107_author_12V_and_15V_output_dividers_imposed_raw_output_and_diode_drop",
        "rows":rows,"passes":sum(q["pass"]for q in rows),"limit_v":LIMIT,"conditional_high_range_v":[min(highs),max(highs)],
        "author_nominal_gate_tolerance_not_specified":True,"actual_gate_level_current_and_LED_qualified":False,
        "whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
