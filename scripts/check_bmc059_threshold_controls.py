"""Conditional finite-ideal threshold controls with literal 68k feeds and loaded tracks."""
import itertools
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_level_dc import spice,A,LIMIT
from scripts.check_super_vcas_slider_cv import segment
FRACTIONS=((0.,0.,0.,0.),(1.,1.,1.,1.),(.25,.75,.3,.7),(.5,.5,.5,.5),(.9,.1,.8,.2))
CVS=((0.,0.),(-5.,5.),(5.,-5.),(1.2,-.7))
RAILS=(12.,15.)
PROBES=("ml","cl","lo","mh","ch","hi",*(f"th{i}"for i in range(7)))
def affine(source,f,feed=0):
    low=100000*f;high=100000*(1-f)+feed
    if low==0:return (0.,0.)
    if high==0:return (source,0.)
    z=1/high+1/low+1/100000
    return (source/high/z,1/100000/z)
def endpoint(rail,cv,fm,fc):
    cm,km=affine(rail,fm,68000);cc,kc=affine(cv,fc)
    summing=(cm+cc)/(A+3-km-kc)
    return [cm+km*summing,cc+kc*summing,-A*summing]
def reference(f,cv,rail):
    ml,cl,lo=endpoint(-rail,cv[0],f[0],f[1])
    mh,ch,hi=endpoint(rail,cv[1],f[2],f[3])
    return [ml,cl,lo,mh,ch,hi,*[lo+(hi-lo)*i/6 for i in range(7)]]
def deck(f,cv,rail):
    lines=["BMC059 conditional manual and CV control paths",f"VrailL vl 0 {-rail}",f"VrailH vh 0 {rail}",f"VcvL cvl 0 {cv[0]}",f"VcvH cvh 0 {cv[1]}"]
    for side,drive,fm,fc in (("l","lo",f[0],f[1]),("h","hi",f[2],f[3])):
        lines += [segment("mup"+side,"v"+side,"m"+side,68000+100000*(1-fm)),segment("mdn"+side,"m"+side,"0",100000*fm),
                  segment("cup"+side,"cv"+side,"c"+side,100000*(1-fc)),segment("cdn"+side,"c"+side,"0",100000*fc),
                  f"Rm{side} m{side} sum{side} 100k",f"Rc{side} c{side} sum{side} 100k",f"Rf{side} {drive} sum{side} 100k",
                  f"Gamp{side} 0 int{side} 0 sum{side} 1",f"Ramp{side} int{side} 0 {A}",f"Eout{side} {drive} 0 int{side} 0 1"]
    lines+=["RouterL lo th0 1k","RouterH hi th6 1k"]
    for j in range(6):
        lines.append(f"Rlad{j} {'lo'if j==0 else 'th'+str(j)} {'hi'if j==5 else 'th'+str(j+1)} 100k")
    return lines+[".op",".end"]
def measure():
    rows=[]
    for f,cv,rail in itertools.product(FRACTIONS,CVS,RAILS):
        w=reference(f,cv,rail);g=spice(deck(f,cv,rail),PROBES);err=max(abs(a-b)for a,b in zip(w,g))
        rows.append({"electrical_fractions_from_ground_end":f,"forced_cv_v":cv,"forced_filtered_rail_v":rail,
                     "expected_v":w,"actual_v":g,"max_error_v":err,
                     "threshold_order":"top_greater"if g[6]>g[-1]else "bottom_greater"if g[6]<g[-1]else "equal",
                     "pass":err<=LIMIT})
    return {"scope":"BMC059_visible_threshold_drivers_and_unloaded_comparator_ladder",
            "rows":rows,"passes":sum(q["pass"]for q in rows),"limit_v":LIMIT,
            "actual_TL074_comparator_inputs_and_body_package_qualified":False,"actual_mechanical_pot_tracking_qualified":False,
            "whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
