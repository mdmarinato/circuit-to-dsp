"""Loaded gain and gain-CV tracks feeding the drawn 120k inverting stage."""
import itertools
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_level_dc import spice
A=100000.
LIMIT=1e-8
POSITIONS=(0.,.25,.5,.75,1.)
def reference(rail,cv,f,g):
    rt=100000*f*(1-f);rc=100000*g*(1-g)
    x=rail*f;y=cv*g;gt=1/(220000+rt);gc=1/(82000+rc)
    m=(x*gt+y*gc)/(gt+gc+(1+A)/120000);o=-A*m
    return [m,o,x-(x-m)*rt*gt,y-(y-m)*rc*gc]
def track(lines,name,lo,hi,f):
    w=lo if f==0 else hi if f==1 else name
    if f>0:lines.append(f"R{name}lo {lo} {w} {100000*f}")
    if f<1:lines.append(f"R{name}hi {w} {hi} {100000*(1-f)}")
    return w
def deck(rail,cv,f,g):
    lines=["BMC109 loaded gain/CV stage",f"Vp vp 0 {rail}",f"Vcv cv 0 {cv}","Vzero zero 0 0"]
    t=track(lines,"gain","zero","vp",f);c=track(lines,"gcv","zero","cv",g)
    lines.extend([f"Rgain {t} minus 220k",f"Rcv {c} minus 82k","Rfb out minus 120k",
        "Gamp 0 internal 0 minus 1",f"Ramp internal 0 {A}","Eamp out 0 internal 0 1",".op",".end"])
    return lines,("minus","out",t,c)
def measure():
    rows=[]
    for rail,cv,f,g in itertools.product((12.,15.),(-5.,0.,5.),POSITIONS,POSITIONS):
        d,p=deck(rail,cv,f,g);a=spice(d,p);w=reference(rail,cv,f,g)
        err=max(abs(x-y)for x,y in zip(a,w))
        rows.append({"rail_v":rail,"cv_v":cv,"gain_fraction":f,"cv_fraction":g,"expected_v":w,"actual_v":a,
            "error_v":err,"numeric_pass":err<=LIMIT,"necessary_rail_refusal":abs(a[1])>=rail,
            "positive_control_output":a[1]>0})
    return {"scope":"BMC109_loaded_gain_and_CV_idealized_memoryless_control_amp_no_tail",
        "rows":rows,"passes":sum(q["numeric_pass"]for q in rows),"limit_v":LIMIT,
        "necessary_rail_refusals":sum(q["necessary_rail_refusal"]for q in rows),
        "positive_control_outputs":sum(q["positive_control_output"]for q in rows),
        "actual_tail_bias_and_TL074_loading_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
