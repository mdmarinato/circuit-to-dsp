"""Version-specific frequency control with finite ideal LF347 summing boundary."""
import itertools
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_level_dc import spice,A,LIMIT
from scripts.check_super_vcas_slider_cv import segment
REVISIONS={"version1":(4700.,100000.),"version1_1":(0.,180000.)}
FRACTIONS=((0.,0.),(.1,.9),(.5,.5),(.9,.1),(1.,1.))
CVS=(-5.,0.,2.5,5.)
RAILS=(12.,15.)
PROBES=("freqw","fmodw","threshold")
def affine(hi,low,top,bottom,feed):
    if top==0:return hi,0.
    if bottom==0:return low,0.
    g=1/top+1/bottom+1/feed
    return (hi/top+low/bottom)/g,1/feed/g
def reference(rev,f,cv,rail):
    lower,feed=REVISIONS[rev];fm,fc=f
    cm,km=affine(rail,-rail,100000*(1-fm),100000*fm+lower,feed)
    cc,kc=affine(cv,0.,100000*(1-fc),100000*fc,100000.)
    s=(cm/feed+cc/100000)/((1-km)/feed+(1-kc)/100000+(A+1)/100000)
    return [cm+km*s,cc+kc*s,-A*s]
def deck(rev,f,cv,rail):
    lower,feed=REVISIONS[rev];fm,fc=f
    lines=["BMC034 conditional frequency controls",f"Vp vp 0 {rail}",f"Vn vn 0 {-rail}",f"Vcv cv 0 {cv}",
           segment("freqtop","vp","freqw",100000*(1-fm)),segment("freqbottom","freqw","vn",100000*fm+lower),
           segment("cvtop","cv","fmodw",100000*(1-fc)),segment("cvbottom","fmodw","0",100000*fc),
           f"Rfreq freqw sum {feed}","Rcv fmodw sum 100k","Rf threshold sum 100k",
           "Gamp 0 internal 0 sum 1",f"Ramp internal 0 {A}","Eout threshold 0 internal 0 1",".op",".end"]
    return lines
def measure():
    rows=[]
    for rev,f,cv,rail in itertools.product(REVISIONS,FRACTIONS,CVS,RAILS):
        w=reference(rev,f,cv,rail);g=spice(deck(rev,f,cv,rail),PROBES)
        err=max(abs(a-b)for a,b in zip(w,g))
        rows.append({"revision":rev,"frequency_fraction_from_pin1":f[0],"FMOD_fraction_from_pin1":f[1],
                     "forced_cv_v":cv,"forced_filtered_rail_v":rail,"expected_v":w,"actual_v":g,
                     "threshold_outside_forced_rails":abs(g[-1])>=rail,"max_error_v":err,"pass":err<=LIMIT})
    return {"scope":"BMC034_distinct_revision_frequency_control_finite_ideal_dc_no_mechanical_taper_claim",
            "rows":rows,"passes":sum(q["pass"]for q in rows),"limit_v":LIMIT,
            "actual_mechanical_taper_and_LF347_headroom_qualified":False,
            "threshold_outside_forced_rails_count":sum(q["threshold_outside_forced_rails"]for q in rows),
            "whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
