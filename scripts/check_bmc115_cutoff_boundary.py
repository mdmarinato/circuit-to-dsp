"""Drawing/prose alternatives for the three-branch cutoff sum."""
import itertools
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_super_vcas_slider_cv import segment
from scripts.check_bmc054_level_dc import spice
FRACTIONS=((0.,0.,0.),(1.,1.,1.),(.5,.5,.5),(.25,.75,.1),(.9,.2,.8),(.1,.9,.25))
PROBES=("cutoff","fcv","trim","mix")
LIMIT=1e-8
def reference(f,cv,cur,shunt):
    branches=[(bottom+(top-bottom)*t,100000*t*(1-t),r)
              for top,bottom,t,r in zip((12.,cv,12.),(-12.,0.,-12.),f,(100000.,47000.,100000.))]
    g=sum(1/(r+z)for v,z,r in branches)+1/150000+(1/1000 if shunt else 0.)
    mix=(sum(v/(r+z)for v,z,r in branches)-12/150000+cur)/g
    return [v+(mix-v)*z/(r+z)for v,z,r in branches]+[mix]
def deck(f,cv,cur,shunt):
    lines=["BMC115 isolated cutoff sum","Vplus vp 0 12","Vminus vn 0 -12",f"Vcv cv1 0 {cv}"]
    for name,upper,lower,t,r in zip(("cutoff","fcv","trim"),("vp","cv1","vp"),("vn","0","vn"),f,(100000,47000,100000)):
        lines += [segment(name+"upper",upper,name,100000*(1-t)),segment(name+"lower",name,lower,100000*t),f"R{name} {name} mix {r}"]
    if shunt:lines.append("Rprose mix 0 1k")
    return lines+["Roffset vn mix 150k",f"Iimposed 0 mix {cur}",".op",".end"]
def measure():
    rows=[];delta=[]
    for f,cv,cur in itertools.product(FRACTIONS,(-5.,0.,5.),(-50e-6,0.,50e-6)):
        vals=[]
        for shunt in (False,True):
            w=reference(f,cv,cur,shunt);a=spice(deck(f,cv,cur,shunt),PROBES);err=max(abs(u-v)for u,v in zip(w,a));vals.append(a[-1])
            rows.append({"electrical_fractions":f,"imposed_cv_v":cv,"imposed_base_injection_a":cur,"alternative":"prose_1k_shunt" if shunt else "drawing_no_base_shunt",
                         "actual_v":a,"expected_v":w,"error_v":err,"numeric_pass":err<=LIMIT})
        delta.append(abs(vals[0]-vals[1]))
    return {"scope":"BMC115_drawing_without_base_shunt_vs_prose_1k_base_shunt_conditional_isolated",
        "rows":rows,"passes":sum(q["numeric_pass"]for q in rows),"limit_v":LIMIT,
        "max_alternative_sum_difference_v":max(delta),"drawing_1k_PNP_collector_not_base":True,
        "actual_fitted_PNP_base_current_topology_and_ladder_bias_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
