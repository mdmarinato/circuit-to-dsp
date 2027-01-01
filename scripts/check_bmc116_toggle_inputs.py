"""Source mode/random pull-downs with distinct open/connected states."""
import itertools
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_level_dc import spice
from scripts.check_super_vcas_slider_cv import segment
LIMIT=1e-8
def ref(v5,closed,rs,leak):
    if not closed:return -100000*leak
    if rs==0:return v5
    return (v5/rs-leak)/(1/rs+1/100000)
def deck(v5,states,rs,leaks):
    lines=["BMC116 mode/random source toggle and 100k pull-downs",f"V5 v5 0 {v5}"]
    for n,closed,leak in zip(("rt","mt"),states,leaks):
        if closed:lines.append(segment(n+"switch","v5",n,rs))
        lines += [f"R{n} {n} 0 100k",f"I{n} {n} 0 {leak}"]
    return lines+[".op",".end"]
def measure():
    rows=[]
    for v5,states,rs,leaks in itertools.product((4.5,5.,5.5),itertools.product((False,True),repeat=2),(0.,1000.),((-1e-6,1e-6),(0.,0.),(1e-6,-1e-6))):
        w=[ref(v5,s,rs,l)for s,l in zip(states,leaks)];a=spice(deck(v5,states,rs,leaks),("rt","mt"));err=max(abs(x-y)for x,y in zip(w,a))
        rows.append({"forced_vdd_v":v5,"closed_toggles_RT_MT":states,"imposed_closed_resistance_ohm":rs,"forced_pin_sink_a":leaks,
                     "actual_v":a,"expected_v":w,"numeric_pass":err<=LIMIT,"error_v":err,
                     "candidate_threshold_decisions_match":all((v>=2 if s else v<=.8)for v,s in zip(a,states)),
                     "within_nominal_supply":all(0<=v<=v5 for v in a)})
    return {"scope":"BMC116_independent_toggle_inputs_forced_without_internal_weak_pullups",
        "rows":rows,"passes":sum(q["numeric_pass"]for q in rows),"limit_v":LIMIT,
        "candidate_threshold_matches":sum(q["candidate_threshold_decisions_match"]for q in rows),
        "nominal_supply_boundary_refusals":sum(not q["within_nominal_supply"]for q in rows),
        "actual_pullup_register_switch_bounce_and_firmware_modes_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
