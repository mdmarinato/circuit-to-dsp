"""Imposed conducting trigger switch and hypothetical fixed LED voltage loads."""
import itertools
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_level_dc import spice,LIMIT
RON=(470.,1050.,1300.)
LEDS=((1.7,1.7),(2.3,2.3))
LOADS=((1000.,1000.),(10000.,10000.),(100000.,100000.))
SELECT=("gate","trigger")
PROBES=("gate_raw","trig_raw","gout","tout","sample_control","i(vledg)","i(vledt)")
def reference(ron,leds,loads,select):
    vg,vt=leds;lg,lt=loads
    g=5.;t=(5/ron+vt/1000)/(1/ron+1/1000+1/(1000+lt)+(1/100000 if select=="trigger"else 0))
    return [g,t,g*lg/(1000+lg),t*lt/(1000+lt),g if select=="gate"else t,(g-vg)/1000,(t-vt)/1000]
def deck(ron,leds,loads,select):
    vg,vt=leds;lg,lt=loads
    lines=["BMC050 conditional gate and trigger", "Vg gate_raw 0 5","Vfive five 0 5",f"Rclosed five trig_raw {ron}",
           "Rg gate_raw gout 1k","Rt trig_raw tout 1k",f"Rgload gout 0 {lg}",f"Rtload tout 0 {lt}",
           "Rledg gate_raw ledg 1k","Rledt trig_raw ledt 1k",f"Vledg ledg 0 {vg}",f"Vledt ledt 0 {vt}",
           f"Vselect {select}_raw sample_control 0"if select=="gate"else"Vselect trig_raw sample_control 0",
           "Rsample sample_control 0 100k",".op",".end"]
    return lines
def measure():
    rows=[]
    for ron,leds,loads,select in itertools.product(RON,LEDS,LOADS,SELECT):
        w=reference(ron,leds,loads,select);g=spice(deck(ron,leds,loads,select),PROBES)
        err=max(abs(a-b)for a,b in zip(w,g));drop=5-g[1];forward=g[5]>=0 and g[6]>=0
        rows.append({"imposed_constant_switch_ohm":ron,"hypothetical_LED_drops_v":leds,"output_loads_ohm":loads,"selector":select,
                     "expected_v_and_a":w,"actual_v_and_a":g,"max_error_v_or_a":err,
                     "candidate_pin4_to_pin3_switch_drop_v":drop,"candidate_avoid_supply_current_drop_condition":drop<=.8,
                     "imposed_forward_LED_current_consistent":forward,"pass":err<=LIMIT and forward})
    return {"scope":"BMC050_gate_and_trigger_loaded_high_phase_conditional_fixed_LED_drop_and_switch_resistance",
            "rows":rows,"passes":sum(q["pass"]for q in rows),"limit_v_or_a":LIMIT,
            "candidate_avoid_supply_current_condition_met":sum(q["candidate_avoid_supply_current_drop_condition"]for q in rows),
            "candidate_avoid_supply_current_condition_refused":sum(not q["candidate_avoid_supply_current_drop_condition"]for q in rows),
            "actual_LED_and_CD4066_supply_current_and_control_behavior_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
