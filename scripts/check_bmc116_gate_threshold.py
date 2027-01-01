"""Source gate comparator threshold with explicit input source loading."""
import itertools
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_level_dc import spice
LIMIT=1e-9
def reference(v5,x,rs):
    return [x*100000/(100000+rs),v5/11]
def deck(v5,x,rs):
    lines=["BMC116 passive gate comparator input",f"V5 v5 0 {v5}","Rtop v5 thresh 100k","Rbottom thresh 0 10k"]
    if rs:lines.extend([f"Vx source 0 {x}",f"Rsrc source gate {rs}"])
    else:lines.append(f"Vx gate 0 {x}")
    return lines+["Rbus gate 0 100k",".op",".end"]
def measure():
    rows=[]
    for v5,x,rs in itertools.product((4.75,5.,5.25),(-1.,0.,.4,.45,.5,1.,5.),(0.,1000.,10000.)):
        w=reference(v5,x,rs);a=spice(deck(v5,x,rs),("gate","thresh"));err=max(abs(i-j)for i,j in zip(w,a))
        rows.append({"imposed_v5_v":v5,"imposed_input_v":x,"imposed_source_ohm":rs,"actual_v":a,"expected_v":w,
                     "numeric_pass":err<=LIMIT,"error_v":err,"ideal_noninverting_decision_high":a[0]>a[1]})
    return {"scope":"BMC116_passive_gate_input_and_threshold_under_imposed_regulator_boundaries",
        "rows":rows,"passes":sum(q["numeric_pass"]for q in rows),"limit_v":LIMIT,
        "actual_comparator_saturation_recovery_and_PIC_gate_pulse_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
