"""Conditional core rectifier, imposed capacitor output and diode conduction states."""
import itertools
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_level_dc import spice,A,LIMIT
DRIVES=(-8.,-5.,-1.,-.2,-.01,.01,.2,1.,5.,8.)
DROPS=(0.,.5,.8)
RAILS=(12.,15.)
PROBES=("minus","rectop","half","summinus","rectified","i(von)")
def reference(v,drop):
    # Ideal virtual summing nodes; imposed diode state is separate from actual device.
    if v>0:return [0.,-drop,0.,0.,-1.65*v,v/100000]
    return [0.,-v+drop,-v,0.,1.65*v,-2*v/100000]
def deck(v,drop):
    lines=["BMC082 forced diode state core",f"Vin coupled 0 {v}","Rin coupled minus 100k","Rfb minus half 100k",
           "Grect 0 ri 0 minus 1",f"Rrect ri 0 {A}","Erect rectop 0 ri 0 1",
           "Rhalf half summinus 100k","Rdry coupled summinus 200k","Rmixfb rectified summinus 330k",
           "Gsum 0 si 0 summinus 1",f"Rsum si 0 {A}","Esum rectified 0 si 0 1"]
    if v>0:lines.append(f"Von minus rectop {drop}")
    else:lines.append(f"Von rectop half {drop}")
    return lines+[".op",".end"]
def measure():
    rows=[]
    for v,drop,rail in itertools.product(DRIVES,DROPS,RAILS):
        w=reference(v,drop);g=spice(deck(v,drop),PROBES)
        err=max(abs(a-b)for a,b in zip(w,g))
        rows.append({"forced_coupled_node_v":v,"imposed_diode_drop_v":drop,"nominal_rail_v":rail,
                     "conducting_branch":"clamp"if v>0 else "half","expected_v_and_a":w,"actual_v_and_a":g,
                     "max_error_v_or_a":err,"numeric_pass":err<=LIMIT and g[-1]>=0,
                     "necessary_rail_refusal":max(abs(g[1]),abs(g[4]))>=rail})
    return {"scope":"BMC082_forced_after_input_capacitor_core_fixed_diode_states_not_physical_rectifier",
            "rows":rows,"numeric_passes":sum(q["numeric_pass"]for q in rows),"rail_refusals":sum(q["necessary_rail_refusal"]for q in rows),
            "limit_v_or_a":LIMIT,"ideal_rectified_output_polarity":"negative_absolute_value_gain_1.65",
            "actual_diode_conduction_and_TL074_headroom_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
