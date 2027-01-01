"""Conditional source logic/load supply-current budget, not regulator certification."""
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_level_dc import spice
LIMIT=1e-8
V=5.
DROP=1.7
def reference(inputs,outputs,load):
    # Static forced high/low gates; exclude all unknown IC quiescent and transition currents.
    pull=sum(bit==0 for bit in inputs)*V/10000
    each=(V-DROP)/1000+(0 if load is None else V/(1000+load))
    return pull+sum(outputs)*each+V/101000
def deck(inputs,outputs,load):
    d=["BMC072 source branch demand forced logic states","Vrail v5 0 5","Rthtop v5 th 100k","Rthbottom th 0 1k"]
    for j,bit in enumerate(inputs):
        d.append(f"Rpull{j} v5 input{j} 10k")
        if not bit:d.append(f"Vcollector{j} input{j} 0 0")
    for j,bit in enumerate(outputs):
        d.extend([f"Vgate{j} {'v5' if bit else '0'} q{j} 0",f"Rout{j} q{j} out{j} 1k"])
        if load is not None:d.append(f"Rload{j} out{j} 0 {load}")
        if bit:d.extend([f"Rled{j} q{j} led{j} 1k",f"Vled{j} led{j} 0 {DROP}"])
    d.append("Bmeter meter 0 V=-i(Vrail)")
    return d+[".op",".end"]
def measure():
    src=json.loads((ROOT/"database/source-revision-audits/bmc072-truth-tables-1142.json").read_text())["rows"]
    rows=[]
    for q in src:
        for load in (None,1000.,10000.):
            inputs=q["input_bits"];outputs=q["original_output_bits"]
            want=reference(inputs,outputs,load);got=spice(deck(inputs,outputs,load),("meter",))[0]
            err=abs(got-want)
            rows.append({"population":q["population"],"input_bits":inputs,"output_bits":outputs,"terminal_load_each_ohm":load,
                         "forced_branch_current_a":got,"expected_a":want,"error_a":err,"numeric_pass":err<=LIMIT,
                         "conditional_10ohm_input_drop_if_input_current_equals_branch_current_v":got*10})
    return {"scope":"BMC072_all_source_boolean_rows_with_forced_output_states_and_static_branch_supply_budget",
            "rows":rows,"passes":sum(q["numeric_pass"]for q in rows),"limit_a":LIMIT,
            "max_branch_current_a":max(q["forced_branch_current_a"]for q in rows),
            "max_conditional_10ohm_input_drop_v":max(q["conditional_10ohm_input_drop_if_input_current_equals_branch_current_v"]for q in rows),
            "IC_quiescent_dynamic_current_regulator_ground_current_and_actual_output_levels_excluded":True,
            "actual_regulator_load_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
