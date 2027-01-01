"""Source trim feasibility and all endpoint boundaries for original DAC."""
import itertools
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_level_dc import spice
from scripts.check_bmc077_ladder_codes import deck as ladder
from scripts.check_super_vcas_slider_cv import segment
R=100000.
LIMIT=1e-7
TARGETS=(1/12,.0834)
def plan(rail,load,target):
    factor=1. if load is None else load/(1000+load)
    required=R*(target/(rail/64*factor)-1)
    trim=min(R,max(0.,required))
    return required,trim,0<=required<=R
def ref(code,rail,load,trim):
    factor=1. if load is None else load/(1000+load)
    return rail*code/64*(1+trim/R)*factor
def deck(code,rail,load,trim):
    d=ladder(code,rail,None)[:-2]
    d.extend(["Eamp amp 0 ladder1 minus 1e9","Rground minus 0 100k",segment("trim","amp","minus",trim),"Rout amp out 1k"])
    if load is not None:d.append(f"Rload out 0 {load}")
    return d+[".op",".end"]
def measure():
    rows=[]
    for rail,load,target in itertools.product((4.75,5.,5.25),(None,1000.,10000.,100000.),TARGETS):
        required,trim,feasible=plan(rail,load,target)
        vals=[]
        for code in (0,1,31,32,63):
            w=ref(code,rail,load,trim);got=spice(deck(code,rail,load,trim),("out",))[0]
            vals.append({"code":code,"actual_v":got,"expected_v":w,"error_v":abs(got-w),"numeric_pass":abs(got-w)<=LIMIT})
        rows.append({"forced_buffer_high_v":rail,"imposed_output_load_ohm":load,"target_LSB_v":target,
                     "required_trim_ohm":required,"bounded_trim_ohm":trim,"target_feasible_within_original_trim":feasible,
                     "observations":vals,"achieved_LSB_v":vals[1]["actual_v"],"target_error_v":abs(vals[1]["actual_v"]-target)})
    return {"scope":"BMC077_original_noninverting_calibration_trim_and_terminal_load_under_forced_bits",
            "rows":rows,"numeric_passes":sum(q["numeric_pass"]for r in rows for q in r["observations"]),"limit_v":LIMIT,
            "feasible_target_cases":sum(q["target_feasible_within_original_trim"]for q in rows),
            "refused_target_cases":sum(not q["target_feasible_within_original_trim"]for q in rows),
            "actual_TL072_headroom_pot_tolerance_calibration_supply_and_physical_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
