"""Equivalent split controlled-source representation, original error limit retained."""
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc077_calibration import deck,ref,LIMIT
from scripts.check_bmc054_level_dc import spice
def split_deck(code,rail,load,trim):
    d=deck(code,rail,load,trim)
    marker="Eamp amp 0 ladder1 minus 1e9"
    if d.count(marker)!=1:raise ValueError("Expected source representation absent")
    i=d.index(marker);d[i:i+1]=["Gamp 0 internal ladder1 minus 1","Ramp internal 0 1e9","Eamp amp 0 internal 0 1"]
    return d
def measure():
    prior=json.loads((ROOT/"database/source-revision-audits/bmc077-calibration-1157.json").read_text())
    rows=[]
    for p in prior["rows"]:
        rail=p["forced_buffer_high_v"];load=p["imposed_output_load_ohm"];trim=p["bounded_trim_ohm"]
        for o in p["observations"]:
            code=o["code"];w=ref(code,rail,load,trim)
            a=spice(split_deck(code,rail,load,trim),("out",))[0]
            e=abs(a-w)
            rows.append({"forced_buffer_high_v":rail,"imposed_output_load_ohm":load,"target_LSB_v":p["target_LSB_v"],
                         "trim_ohm":trim,"original_target_feasible":p["target_feasible_within_original_trim"],"code":code,
                         "prior_error_v":o["error_v"],"prior_pass":o["numeric_pass"],"conditioned_actual_v":a,"expected_v":w,
                         "conditioned_error_v":e,"numeric_pass":e<=LIMIT})
    return {"scope":"BMC077_mathematically_equivalent_split_ideal_amplifier_representation",
            "rows":rows,"prior_passes":sum(q["prior_pass"]for q in rows),"conditioned_passes":sum(q["numeric_pass"]for q in rows),
            "recovered_prior_refusals":sum(not q["prior_pass"]and q["numeric_pass"]for q in rows),
            "new_refusals":sum(q["prior_pass"]and not q["numeric_pass"]for q in rows),
            "original_limit_v":LIMIT,"original_trim_feasibility_unchanged":True,
            "actual_TL072_headroom_fitted_values_and_physical_accuracy_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
