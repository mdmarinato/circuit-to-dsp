"""Source threshold and CV potentiometer loading, grounded CV normal retained."""
import itertools
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_level_dc import spice
FRAC=(0.,.25,.5,.75,1.)
CVFRAC=(0.,.5,1.)
BUILDS=((12.,100000.),(15.,100000.),(15.,120000.),(15.,150000.))
CVS=(-5.,0.,5.)
LIMIT=1e-8
PROBES=("threshold","tw","cw")
def reference(rail,feed,f,g,cv):
    a=rail*(2*f-1);b=cv*g
    rt=100000*f*(1-f);rc=100000*g*(1-g)
    t=(a/(feed+rt)+b/(100000+rc))/(1/(feed+rt)+1/(100000+rc))
    return [t,a-(a-t)*rt/(feed+rt),b-(b-t)*rc/(100000+rc)]
def track(lines,name,lo,hi,f):
    w=lo if f==0 else hi if f==1 else name
    if f>0:lines.append(f"R{name}lo {lo} {w} {100000*f}")
    if f<1:lines.append(f"R{name}hi {w} {hi} {100000*(1-f)}")
    return w
def deck(rail,feed,f,g,cv):
    lines=["BMC107 loaded threshold",f"Vp vp 0 {rail}",f"Vn vn 0 {-rail}",f"Vcv cv 0 {cv}"]
    # Even a CV normal at zero is a source, preserving the track resistance.
    t=track(lines,"tw","vn","vp",f);c=track(lines,"cw","zero","cv",g)
    lines+=["Vzero zero 0 0",f"Rtf {t} threshold {feed}",f"Rcf {c} threshold 100k",".op",".end"]
    return lines,("threshold",t,c)
def measure():
    rows=[]
    for (rail,feed),f,g,cv in itertools.product(BUILDS,FRAC,CVFRAC,CVS):
        d,p=deck(rail,feed,f,g,cv);a=spice(d,p);w=reference(rail,feed,f,g,cv)
        err=max(abs(x-y)for x,y in zip(a,w))
        rows.append({"rail_v":rail,"threshold_feed_ohm":feed,"threshold_fraction":f,"cv_fraction":g,
            "imposed_cv_v":cv,"ground_normal_equivalent":cv==0,"expected_v":w,"actual_v":a,
            "max_error_v":err,"pass":err<=LIMIT})
    # Source prose suggests an unplugged CV knob does not affect threshold.
    # For finite track resistance the original passive network can select another threshold.
    normal=[q for q in rows if q["rail_v"]==12 and q["imposed_cv_v"]==0 and q["threshold_fraction"]==1]
    span=max(q["actual_v"][0]for q in normal)-min(q["actual_v"][0]for q in normal)
    return {"scope":"BMC107_loaded_passive_threshold_network_infinite_comparator_input_impedance",
        "rows":rows,"passes":sum(q["pass"]for q in rows),"limit_v":LIMIT,
        "grounded_CV_knob_threshold_span_at_positive_endpoint_v":span,
        "actual_comparator_input_bias_taper_and_ground_normal_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
