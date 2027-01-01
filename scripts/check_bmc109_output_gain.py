"""Literal final noninverting stage, independent imposed clip node and loads."""
import itertools
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_level_dc import spice
A=100000.
LIMIT=1e-8
DRIVES=(-2.2,-1.,0.,1.,2.2)
LOADS=(10000.,100000.,1000000.)
def reference(v,load):
    out=A*v/(1+A*(100000/320000))
    return [out*100000/320000,out,out*load/(load+1000)]
def deck(v,load):
    return ["BMC109 literal noninverting final amplifier",f"Vin clip 0 {v}","Rground minus 0 100k","Rfb amp minus 220k",
        f"Gamp 0 internal clip minus 1",f"Ramp internal 0 {A}","Eamp amp 0 internal 0 1",
        "Rout amp out 1k",f"Rload out 0 {load}",".op",".end"]
def measure():
    rows=[]
    for v,l in itertools.product(DRIVES,LOADS):
        w=reference(v,l);a=spice(deck(v,l),("minus","amp","out"));err=max(abs(x-y)for x,y in zip(a,w))
        rows.append({"imposed_clip_v":v,"load_ohm":l,"expected_v":w,"actual_v":a,"max_error_v":err,
            "numeric_pass":err<=LIMIT,"prose_gain_error_v":abs(a[1]-2.2*v)})
    return {"scope":"BMC109_literal_final_noninverting_stage_forced_clip_node",
        "rows":rows,"passes":sum(q["numeric_pass"]for q in rows),"limit_v":LIMIT,
        "source_prose_gain":2.2,"literal_ideal_gain":3.2,"finite_memoryless_gain":A/(1+A/3.2),
        "actual_LED_drop_and_TL072_headroom_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
