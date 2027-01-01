"""Original gate output/LED branches and conditional loaded output level."""
import itertools
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_level_dc import spice
LIMIT=1e-8
def ref(v,led,load):
    out=v if load is None else v*load/(1000+load)
    current=(v-out)/1000
    led_i=max(0.,v-led)/1000
    return [out,current,led_i,current+led_i]
def deck(v,led,load):
    d=["BMC072 forced gate Q output and original 1k branches",f"Vq q 0 {v}","Rout q out 1k"]
    if load is not None:d.append(f"Rload out 0 {load}")
    if v>led:d.extend([f"Vled ledtop 0 {led}","Rled q ledtop 1k","Eled ledma 0 q ledtop 1"])
    else:d.append("Vledma ledma 0 0")
    return d+[".op",".end"]
def measure():
    rows=[]
    for v,led,load in itertools.product((0.,3.5,4.,4.6,5.),(1.7,2.2),(None,1000.,10000.,100000.)):
        out,ima=spice(deck(v,led,load),("out","ledma"))
        current=(v-out)/1000;got=[out,current,ima/1000,current+ima/1000]
        w=ref(v,led,load);err=max(abs(p-q)for p,q in zip(got,w))
        rows.append({"forced_Q_v":v,"imposed_LED_drop_v":led,"imposed_terminal_load_ohm":load,
                     "actual":got,"error":err,"numeric_pass":err<=LIMIT,
                     "forced_5v_not_4_95_at_terminal":v==5 and out<4.95,
                     "candidate_4001_at_4_6v_demand_exceeds_guaranteed_minimum":None if v!=4.6 else got[-1]>.00051})
    return {"scope":"BMC072_original_gate_output_1k_series_and_1k_LED_branch_forced_Q",
            "rows":rows,"passes":sum(q["numeric_pass"]for q in rows),"limit":LIMIT,
            "forced_5v_terminal_below_4_95_cases":sum(q["forced_5v_not_4_95_at_terminal"]for q in rows),
            "candidate_4001_current_demand_above_table_minimum_cases":sum(q["candidate_4001_at_4_6v_demand_exceeds_guaranteed_minimum"]is True for q in rows),
            "actual_six_gate_population_drive_and_LED_IV_fanout_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
