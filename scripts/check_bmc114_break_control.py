"""Visible break control with imposed ideal CV and unloaded diode ladders."""
import itertools
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_level_dc import spice
from scripts.check_super_vcas_slider_cv import segment
LIMIT=1e-6
def ref(rail,f,cv,g):
    feed=200000. if rail==12 else 270000.
    a=f*rail/(feed+100000*f*(1-f))
    b=g*cv/(100000+100000*g*(1-g))
    neg=-100000*(a+b)
    return [neg,-neg,-neg*2/3,-neg/3,neg/3,neg*2/3]
def deck(rail,f,cv,g):
    feed=200000 if rail==12 else 270000
    return ["BMC114 loaded break control and unloaded ladders",f"Vrail rail 0 {rail}",f"Vcv cv 0 {cv}",
       segment("btop","rail","wb",100000*(1-f)),segment("bbot","wb","0",100000*f),
       segment("ctop","cv","wc",100000*(1-g)),segment("cbot","wc","0",100000*g),
       f"Rb wb negsum {feed}","Rc wc negsum 100k","Rfb neg negsum 100k",
       "Gneg 0 ni 0 negsum 1","Rni ni 0 1e9","Eneg neg 0 ni 0 1",
       "Ri neg possum 100k","Rpf pos possum 100k","Gpos 0 pi 0 possum 1","Rpi pi 0 1e9","Epos pos 0 pi 0 1",
       "Rp1 pos p2 100k","Rp2 p2 p1 100k","Rp3 p1 0 100k",
       "Rn1 neg n2 100k","Rn2 n2 n1 100k","Rn3 n1 0 100k",".op",".end"]
def measure():
    rows=[]
    for rail,f,cv,g in itertools.product((12.,15.),(0.,.25,.5,1.),(-5.,0.,5.),(0.,.5,1.)):
        w=ref(rail,f,cv,g);a=spice(deck(rail,f,cv,g),("neg","pos","p2","p1","n1","n2"));err=max(abs(x-y)for x,y in zip(w,a))
        rows.append({"forced_rails_v":rail,"break_electrical_fraction":f,"forced_cv_v":cv,"cv_electrical_fraction":g,
                     "actual_v":a,"expected_v":w,"error_v":err,"numeric_pass":err<=LIMIT,
                     "ordered_positive_break":w[1]>0,"within_nominal_rails":abs(w[0])<rail})
    return {"scope":"BMC114_two_source_supply_variants_loaded_controls_unloaded_threshold_ladders",
        "rows":rows,"passes":sum(x["numeric_pass"]for x in rows),"limit_v":LIMIT,
        "reversed_break_count":sum(x["expected_v"][1]<0 for x in rows),
        "zero_break_count":sum(x["expected_v"][1]==0 for x in rows),
        "rail_boundary_count":sum(not x["within_nominal_rails"]for x in rows),
        "actual_diode_threshold_loading_and_TL074_headroom_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
