"""Asymmetric held raw comparator voltages can yield overlapping input requests."""
import itertools
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc107_shockley_logic import reference,deck,PROBES,spice,decisions,LIMIT
PAIRS=((9.,2.),(2.,9.),(9.,9.),(9.,-9.),(-9.,9.),(-9.,-9.),(-9.,-2.),(-2.,-9.))
def raw_margins(v):
    return [v[0],v[1]-v[2],v[3]-v[4],-v[5]]
def measure():
    rows=[]
    for rail,(a,b) in itertools.product((12.,15.),PAIRS):
        want=reference(rail,a,b);got=spice(deck(rail,a,b),PROBES)
        err=max(abs(x-y)for x,y in zip(got,want))
        expected=[a>0 and b>0,a>0 and b<0,b>0 and a<0,a<0 and b<0]
        observed=decisions(got)
        rows.append({"rail_v":rail,"raw_v":[a,b],"expected_v":want,"actual_v":got,
            "max_error_v":err,"numeric_pass":err<=LIMIT,"input_margins_v":raw_margins(got),
            "expected_logic_word":expected,"observed_input_requests":observed,
            "one_hot_refusal":sum(observed)!=1,"functional_pass":observed==expected})
    return {"scope":"BMC107_generic_static_asymmetric_raw_level_comparator_input_requests",
        "rows":rows,"numeric_passes":sum(q["numeric_pass"]for q in rows),
        "functional_passes":sum(q["functional_pass"]for q in rows),
        "one_hot_refusals":sum(q["one_hot_refusal"]for q in rows),
        "prior_weak_swing_refusals_retained":12,"prior_equal_boundary_refusals_retained":8,
        "physical_gate_voltage_duration_and_amplifier_recovery_qualified":False,
        "whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
