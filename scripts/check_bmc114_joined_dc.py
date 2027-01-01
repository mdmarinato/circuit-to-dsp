"""Joined conditional source-literal ladder, ideal buffers, mixer and final stage."""
import itertools
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc114_loaded_ladder import NODES,reference as ladder_ref,deck as ladder_deck
from scripts.check_bmc114_mixer_finite import finite
from scripts.check_bmc114_mixer_dc import deck as mixer_deck
from scripts.check_bmc114_zener_feedback import ref as final_ref,deck as final_deck
from scripts.check_bmc054_level_dc import spice
LIMIT=2e-5
CONTROLS=((.5,)*5,(0.,.25,.5,.75,1.),(.9,.5,.1,.5,.9))
def reference(br,x,f,load):
    l,_=ladder_ref(br,x,.2,20.)
    m=finite(f,l[4:])
    o=final_ref(m[2],.6,40.,load)
    return [*l,*m[:3],*o]
def deck(br,x,f,load):
    lines=ladder_deck(br,x,.2,20.)[:-2]
    raw,_=mixer_deck(f,[0.]*5)
    for line in raw[1:-2]:
        label,*tokens=line.split()
        if label.startswith("Vband"):
            i=int(label[5:])
            lines.append(f"Eband{i} x{i} 0 {NODES[i+4]} 0 1")
            continue
        lines.append(" ".join([label,*[{"plus":"mixplus","minus":"mixminus","out":"mixout","int":"mixint"}.get(t,t)for t in tokens]]))
    for line in final_deck(0.,.6,40.,load)[1:-2]:
        label,*tokens=line.split()
        if label=="Vin":continue
        lines.append(" ".join([label[0]+"final"+label[1:],*["mixout" if t=="in" else t for t in tokens]]))
    return lines+[".op",".end"]
def measure():
    rows=[]
    for br,x,f,load in itertools.product((1.,3.),(-6.,-2.,0.,2.,6.),CONTROLS,(10000.,100000.)):
        w=reference(br,x,f,load);a=spice(deck(br,x,f,load),(*NODES,"mixminus","mixplus","mixout","minus","amp","out"))
        err=max(abs(p-q)for p,q in zip(w,a))
        rows.append({"forced_break_v":br,"imposed_input_v":x,"electrical_fractions_from_pin1":f,"imposed_load_ohm":load,
             "actual_v":a,"expected_v":w,"error_v":err,"numeric_pass":err<=LIMIT,
             "ordered_loaded_ladder":br>=w[0]>=w[1]>=0>=w[2]>=w[3]>=-br,
             "mixer_inside_nominal_12v_rails":abs(w[11])<12,"output_inside_nominal_5p1v":abs(w[-1])<=5.1})
    return {"scope":"BMC114_joined_conditional_DC_ladder_mixer_final_generic_diodes",
        "rows":rows,"passes":sum(q["numeric_pass"]for q in rows),"limit_v":LIMIT,
        "unordered_ladder_count":sum(not q["ordered_loaded_ladder"]for q in rows),
        "mixer_rail_refusals":sum(not q["mixer_inside_nominal_12v_rails"]for q in rows),
        "output_boundary_refusals":sum(not q["output_inside_nominal_5p1v"]for q in rows),
        "actual_diode_models_opamps_and_full_source_graph_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
