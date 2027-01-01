"""Original loaded Q output at candidate tabulated source-current conditions."""
import itertools
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_level_dc import spice
from scripts.check_bmc071_cd4001_candidate import TABLE
LIMIT=1e-8
def ref(v,led,load):
    bottom=2200 if load is None else 1/(1/2200+1/load)
    signal=v/(2700+bottom)
    led_i=max(0.,v-led)/1000
    return [v*bottom/(2700+bottom),signal,led_i,signal+led_i]
def deck(v,led,load):
    d=["BMC071 original NOR output and LED load",f"Vq q 0 {v}","Rseries q out 2.7k","Rbottom out 0 2.2k","Esignal current 0 q out 0.37037037037037037"]
    if load is not None:d.append(f"Rload out 0 {load}")
    if v>led:d.extend([f"Vled ledtop 0 {led}","Rled q ledtop 1k","Eled ledma 0 q ledtop 1"])
    else:d.append("Vledma ledma 0 0")
    return d+[".op",".end"]
def measure():
    rows=[]
    for cond,led,load in itertools.product(TABLE+[{"vdd_v":12.,"output_high_test_v":12.,"source_current_min_25c_a":None,"source_current_min_full_temp_a":None}],(1.7,2.2),(None,10000.,100000.)):
        v=cond["output_high_test_v"];w=ref(v,led,load)
        a=spice(deck(v,led,load),("out","current","ledma"));got=[a[0],a[1]/1000,a[2]/1000,(a[1]+a[2])/1000]
        e=max(abs(p-q)for p,q in zip(w,got));g=cond["source_current_min_25c_a"]
        rows.append({"candidate_vdd_v":cond["vdd_v"],"forced_Q_v":v,"imposed_LED_drop_v":led,"output_load_ohm":load,
                     "actual":got,"error":e,"numeric_pass":e<=LIMIT,"guaranteed_source_current_at_same_doc_condition_25c_a":g,
                     "demand_above_tabulated_minimum":None if g is None else got[-1]>g,
                     "forced_terminal_above_nominal_5V":got[0]>5})
    return {"scope":"BMC071_original_Q_output_branch_demand_at_pinned_candidate_table_points_and_imposed_12v",
            "rows":rows,"passes":sum(q["numeric_pass"]for q in rows),"limit":LIMIT,
            "table_point_demands_above_minimum":sum(q["demand_above_tabulated_minimum"] is True for q in rows),
            "no_12v_guarantee_cases":sum(q["demand_above_tabulated_minimum"] is None for q in rows),
            "actual_CD4001_output_swing_current_limit_feedback_input_leakage_and_LED_IV_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
