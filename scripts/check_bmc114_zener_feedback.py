"""Conditional anti-series zener-pair terminal law, output resistor and loads."""
import itertools
import json
import sys
from pathlib import Path
from scipy.optimize import brentq
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_level_dc import spice
LIMIT=2e-6
A=1e9
def current(v,threshold,r):
    return max((v-threshold)/r,0.)-max((-v-threshold)/r,0.)
def ref(x,vf,r,load):
    threshold=5.1+vf
    # Output-side potential y, virtual minus=-y/A and common pair voltage.
    def residual(y):
        minus=-y/A;d=y-minus
        return (x-minus)/100000+d/120000+current(d,threshold,r)
    y=brentq(residual,-100.,100.,xtol=1e-13)
    minus=-y/A
    return [minus,y,y*load/(1000+load)]
def deck(x,vf,r,load):
    threshold=5.1+vf
    return ["BMC114 conditional symmetric anti-series zener terminal law",
            f"Vin in 0 {x}","Rin in minus 100k","Rfb amp minus 120k",
            f"Bpair amp minus I=max((v(amp,minus)-{threshold})/{r},0)-max((-v(amp,minus)-{threshold})/{r},0)",
            "Gamp 0 internal 0 minus 1","Ramp internal 0 1e9","Eamp amp 0 internal 0 1",
            "Rout amp out 1k",f"Rload out 0 {load}",".op",".end"]
def measure():
    rows=[]
    for x,(vf,r),load in itertools.product((-10.,-6.,-5.,-4.,-1.,0.,1.,4.,5.,6.,10.),((.6,40.),(.8,100.)),(10000.,100000.)):
        w=ref(x,vf,r,load);a=spice(deck(x,vf,r,load),("minus","amp","out"));err=max(abs(p-q)for p,q in zip(w,a))
        rows.append({"imposed_mixer_v":x,"generic_forward_v":vf,"generic_pair_series_ohm":r,
          "imposed_load_ohm":load,"actual_v":a,"expected_v":w,"error_v":err,"numeric_pass":err<=LIMIT,
          "pair_conducting":abs(w[1]-w[0])>5.1+vf,"outside_nominal_author_5p1v":abs(w[2])>5.1})
    return {"scope":"BMC114_final_inverter_conditional_antiseries_zener_terminal_law",
        "rows":rows,"passes":sum(q["numeric_pass"]for q in rows),"limit_v":LIMIT,
        "loaded_output_above_nominal_5p1v":sum(q["outside_nominal_author_5p1v"]for q in rows),
        "actual_1N4733_forward_breakdown_dynamic_law_and_opamp_swing_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
