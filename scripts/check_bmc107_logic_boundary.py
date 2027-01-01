"""Locate and hold out conditional equal-magnitude raw logic boundaries."""
import itertools
import json
import sys
from pathlib import Path
from scipy.optimize import brentq
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc107_shockley_logic import reference,deck,PROBES,decisions,spice
LIMIT=2e-5
def truth(word):
    a,b=[x>0 for x in word]
    return [a and b,a and not b,b and not a,not(a or b)]
def margins(nodes,word):
    x=[nodes[0],nodes[1]-nodes[2],nodes[3]-nodes[4],-nodes[5]]
    return [z*(1 if state else -1)for z,state in zip(x,truth(word))]
def measure():
    rows=[]
    for rail,word in itertools.product((12.,15.),itertools.product((-1,1),repeat=2)):
        def f(s):return min(margins(reference(rail,s*word[0],s*word[1]),word))
        boundary=brentq(f,.001,rail,xtol=1e-10)
        for factor in (.99,1.01):
            raw=[boundary*factor*x for x in word]
            actual=spice(deck(rail,*raw),PROBES);expected=reference(rail,*raw)
            err=max(abs(a-b)for a,b in zip(actual,expected))
            m=min(margins(actual,word));rows.append({"rail_v":rail,"word":word,"equal_magnitude_zero_margin_boundary_v":boundary,
                "factor":factor,"raw_v":raw,"actual_v":actual,"expected_v":expected,"min_signed_decision_margin_v":m,
                "numeric_pass":err<=LIMIT,"expected_word_observed":decisions(actual)==truth(word),
                "correct_boundary_side":(m>0)==(factor>1)})
    return {"scope":"BMC107_generic_static_equal_magnitude_zero_margin_logic_boundary",
        "rows":rows,"numeric_passes":sum(q["numeric_pass"]for q in rows),"boundary_side_passes":sum(q["correct_boundary_side"]for q in rows),
        "below_boundary_refusals":sum(not q["expected_word_observed"]for q in rows if q["factor"]<1),
        "actual_device_minimum_swing_or_timing_qualified":False,"prior_weak_swing_logic_refusals_retained":12,
        "whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
