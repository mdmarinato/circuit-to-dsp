"""Static zero crossings bounding overlap, with no time interpretation."""
import itertools
import json
import sys
from pathlib import Path
from scipy.optimize import brentq
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc107_asymmetric_logic import reference,deck,spice,PROBES,raw_margins,LIMIT
DELTA=.01
def measure():
    rows=[];bounds=[]
    for rail,swap in itertools.product((12.,15.),(False,True)):
        def pair(x):return (x,9.)if swap else (9.,x)
        only=2 if swap else 1
        def fn(x,k):return raw_margins(reference(rail,*pair(x)))[k]
        start=brentq(lambda x:fn(x,0),-9,9,xtol=1e-11)
        end=brentq(lambda x:fn(x,only),-9,9,xtol=1e-11)
        bounds.append({"rail_v":rail,"swap":swap,"both_zero_crossing_v":start,
            "only_zero_crossing_v":end,"static_overlap_interval_v":end-start})
        for boundary,k in ((start,0),(end,only)):
            for side in (-1,1):
                x=boundary+side*DELTA;a,b=pair(x)
                w=reference(rail,a,b);g=spice(deck(rail,a,b),PROBES);m=raw_margins(g)
                err=max(abs(v-v0)for v,v0 in zip(w,g))
                rows.append({"rail_v":rail,"swap":swap,"raw_v":[a,b],"crossing":"BOTH"if k==0 else "ONLY",
                    "bracket_side":side,"actual_v":g,"expected_v":w,"max_error_v":err,"numeric_pass":err<=LIMIT,
                    "margin_v":m[k],"correct_bracket":bool((m[k]>0)==(side>0 if k==0 else side<0)),
                    "both_and_only_requested":m[0]>0 and m[only]>0})
    return {"scope":"BMC107_static_generic_asymmetric_voltage_overlap_brackets_not_time",
        "boundaries":bounds,"rows":rows,"delta_v":DELTA,
        "numeric_passes":sum(q["numeric_pass"]for q in rows),"bracket_passes":sum(q["correct_bracket"]for q in rows),
        "inside_overlap_holdouts":sum(q["both_and_only_requested"]for q in rows),
        "previous_asymmetric_refusals_retained":4,"physical_duration_and_device_recovery_qualified":False,
        "whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
