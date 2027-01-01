"""Joined arithmetic and literal ABS_DIF using the actual difference node."""
import itertools
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc113_arithmetic_dc import reference as arithmetic,deck as arithmetic_deck,PROBES,spice
from scripts.check_bmc113_abs_difference import reference as abs_ref,deck as abs_deck
LIMIT=1e-7
PAIRS=((-5.,2.),(5.,-2.),(-2.,-5.),(2.,5.),(0.,1.),(1.,0.))
DROPS=(0.,.5,.8)
LOADS=(10000.,100000.)
def reference(a,b,d,l):
    w=arithmetic(a,b,l)
    return w+abs_ref(w[2],d,l)
def deck(a,b,d,l):
    if a==b:raise ValueError("Diode transition state unresolved")
    lines=arithmetic_deck(a,b,l)[:-2]
    rect=abs_deck(a-b,d,l)[2:-2]
    # Join actual arithmetic raw difference node, not its loaded jack.
    return lines+[" ".join("diff"if part=="in" else part for part in line.split())for line in rect]+[".op",".end"]
def measure():
    rows=[]
    for (a,b),d,l in itertools.product(PAIRS,DROPS,LOADS):
        w=reference(a,b,d,l);g=spice(deck(a,b,d,l),(*PROBES,"m","raw","half","s","amp","out","i(von)"))
        err=max(abs(a-b)for a,b in zip(w,g))
        rows.append({"a_v":a,"b_v":b,"imposed_drop_v":d,"load_ohm":l,"actual":g,"expected":w,
            "error_v_or_a":err,"numeric_pass":err<=LIMIT and g[-1]>=0,
            "literal_abs_error_v":abs(g[-3]-.5*abs(a-b)),"prose_abs_error_v":abs(g[-3]-abs(a-b))})
    return {"scope":"BMC113_joined_four_arithmetic_outputs_with_imposed_rectifier_branch",
        "rows":rows,"passes":sum(q["numeric_pass"]for q in rows),"limit_v_or_a":LIMIT,
        "prior_8_rail_and_6_exact_transition_refusals_retained":True,
        "actual_diode_and_device_load_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
