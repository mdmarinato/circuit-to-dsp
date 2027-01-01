"""Loaded original Length/CV tracks and cascaded ideal summing stages."""
import itertools
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_level_dc import spice
from scripts.check_super_vcas_slider_cv import segment
A=1e9
LIMIT=1e-7
def ref(rail,f,cv,g):
    # Measured electrical fraction from the ground-connected end of both tracks.
    low=1000+100000*f;up=22000+100000*(1-f)
    length=rail*(1/(1/low+1/100000))/(up+1/(1/low+1/100000))
    w=cv*g*100000/(100000+100000*g*(1-g))
    return [length,w,-(length+w),length+w]
def deck(rail,f,cv,g):
    d=["BMC070 loaded source length and CV",f"Vrail vp 0 {rail}",f"Vcontrol control 0 {cv}",
       f"Rlenup vp len {22000+100000*(1-f)}",f"Rlenlow len 0 {1000+100000*f}",
       segment("cvtop","control","cvw",100000*(1-g)),segment("cvbottom","cvw","0",100000*g),
       "Rlenin len minus1 100k","Rcvin cvw minus1 100k","Rfb1 inv minus1 100k","Gamp1 0 ni1 0 minus1 1","Ramp1 ni1 0 1e9","Eamp1 inv 0 ni1 0 1",
       "Rin2 inv minus2 100k","Rfb2 th minus2 100k","Gamp2 0 ni2 0 minus2 1","Ramp2 ni2 0 1e9","Eamp2 th 0 ni2 0 1"]
    return d+[".op",".end"]
def measure():
    rows=[]
    for rail,f,cv,g in itertools.product((12.,15.),(0.,.25,.5,.75,1.),(-5.,0.,5.),(0.,.5,1.)):
        w=ref(rail,f,cv,g);a=spice(deck(rail,f,cv,g),("len","cvw","inv","th"));err=max(abs(p-q)for p,q in zip(a,w))
        rows.append({"forced_positive_rail_v":rail,"length_fraction_from_ground_end":f,"imposed_external_cv_v":cv,
                     "cv_fraction_from_ground_end":g,"actual_v":a,"ideal_v":w,"error_v":err,"numeric_pass":err<=LIMIT,
                     "threshold_nonpositive":a[-1]<=0,"threshold_ge_forced_positive_rail":a[-1]>=rail})
    return {"scope":"BMC070_source_length_and_CV_loaded_dc_ideal_two_inverters","rows":rows,"passes":sum(q["numeric_pass"]for q in rows),
            "limit_v":LIMIT,"nonpositive_threshold_cases":sum(q["threshold_nonpositive"]for q in rows),
            "threshold_ge_rail_cases":sum(q["threshold_ge_forced_positive_rail"]for q in rows),
            "actual_pot_taper_headroom_comparator_and_gate_time_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
