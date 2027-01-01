"""Exact six-bit source R/2R network under imposed logic levels and receiver load."""
import itertools
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_level_dc import spice
R=100000.
LIMIT=1e-8
def bits(code):
    if not 0<=code<=63:raise ValueError("Six-bit code outside source population")
    return [(code>>(5-j))&1 for j in range(6)]
def reference(code,rail,load):
    factor=1. if load is None else load/(R+load)
    return rail*code/64*factor
def deck(code,rail,load):
    d=["BMC077 original 100k/200k R2R source ladder"]
    for j,b in enumerate(bits(code),1):
        d.extend([f"Vbit{j} bit{j} 0 {rail*b}",f"Rbranch{j} bit{j} ladder{j} 200k"])
        if j<6:d.append(f"Rlink{j} ladder{j} ladder{j+1} 100k")
    d.append("Rterm ladder6 0 200k")
    if load is not None:d.append(f"Rload ladder1 0 {load}")
    return d+[".op",".end"]
def measure():
    rows=[]
    for rail,load,code in itertools.product((4.75,5.,5.25),(None,1000000.),range(64)):
        want=reference(code,rail,load);got=spice(deck(code,rail,load),("ladder1",))[0];e=abs(got-want)
        rows.append({"forced_high_v":rail,"imposed_ladder_load_ohm":load,"code":code,"bits_MSB_first":bits(code),
                     "expected_v":want,"actual_v":got,"error_v":e,"numeric_pass":e<=LIMIT})
    groups=[]
    for rail,load in itertools.product((4.75,5.,5.25),(None,1000000.)):
        vals=[q["actual_v"]for q in rows if (q["forced_high_v"],q["imposed_ladder_load_ohm"])==(rail,load)]
        steps=[b-a for a,b in zip(vals,vals[1:])]
        groups.append({"forced_high_v":rail,"imposed_ladder_load_ohm":load,"min_step_v":min(steps),"max_step_v":max(steps),
                       "code_63_v":vals[-1],"strictly_monotonic":all(q>0 for q in steps)})
    return {"scope":"BMC077_source_r2r_ideal_resistors_and_forced_buffer_levels_all_64_codes",
            "rows":rows,"passes":sum(q["numeric_pass"]for q in rows),"groups":groups,"limit_v":LIMIT,
            "actual_CD4050_output_impedance_resistor_tolerance_and_TL072_input_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
