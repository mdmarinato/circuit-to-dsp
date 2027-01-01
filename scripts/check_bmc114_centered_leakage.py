"""An individual centered track is not necessarily a null on shared mixer buses."""
import itertools
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc114_mixer_dc import deck as mixer_deck
from scripts.check_bmc114_zener_feedback import deck as final_deck
from scripts.check_bmc054_level_dc import spice
LIMIT=1e-6
def analytic(off,endpoint,driven,x):
    if off is None:return [(.5*x/35000)/(1/100000+5*.5/35000)]*2+[0.,0.]
    if driven==off:raise ValueError("Use a distinct centered band")
    p=(.5*x/35000)/(1/100000+4*.5/35000+(1/10000 if endpoint==1 else 0))
    y=(-10 if endpoint==1 else 10)*p
    return [p,p,y,-1.2*y*100000/101000]
def measurement(off,endpoint,driven,x):
    f=[.5]*5
    if off is not None:f[off]=endpoint
    v=[0.]*5;v[driven]=x
    raw,_=mixer_deck(f,v)
    lines=[raw[0]]
    for line in raw[1:-2]:
        label,*parts=line.split()
        lines.append(" ".join([label,*[{"plus":"mixplus","minus":"mixminus","out":"mixout","int":"mixint"}.get(t,t)for t in parts]]))
    for line in final_deck(0.,.6,40.,100000.)[1:-2]:
        label,*tokens=line.split()
        if label=="Vin":continue
        lines.append(" ".join([label[0]+"final"+label[1:],*["mixout" if t=="in" else t for t in tokens]]))
    return spice(lines+[".op",".end"],("mixminus","mixplus","mixout","out"))
def measure():
    rows=[]
    cases=[(off,end,drive,x)for off,end,drive,x in itertools.product(range(5),(0.,1.),range(5),(-1.,1.))if off!=drive]
    cases.extend((None,None,drive,x)for drive,x in itertools.product(range(5),(-1.,1.)))
    for off,end,drive,x in cases:
        w=analytic(off,end,drive,x);a=measurement(off,end,drive,x);err=max(abs(i-j)for i,j in zip(w,a))
        rows.append({"off_center_track_index":off,"off_center_electrical_fraction":end,"driven_centered_track_index":drive,
                    "imposed_band_v":x,"expected_v":w,"actual_v":a,"error_v":err,"numeric_pass":err<=LIMIT,
                    "independent_mute_mutant_rejected":abs(a[-1])>LIMIT,"inactive_generic_zener":abs(w[-1])*1.01<5.7})
    return {"scope":"BMC114_shared_mixer_individual_centered_track_imposed_basis_holdout",
        "rows":rows,"passes":sum(q["numeric_pass"]for q in rows),"limit_v":LIMIT,
        "independent_mute_mutant_refusals":sum(q["independent_mute_mutant_rejected"]for q in rows),
        "actual_waveform_realizability_fitted_taper_and_physical_circuit_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
