"""Five source band feeds share both differential mixer buses."""
import itertools
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_level_dc import spice
LIMIT=1e-5
POSITIONS=((.5,)*5,(0.,)*5,(1.,)*5,(0.,.25,.5,.75,1.),(1.,.75,.5,.25,0.),
           (0.,.5,.5,.5,.5),(.5,.5,1.,.5,.5),(.5,.5,.5,.5,0.))
DRIVES=((0.,)*5,(1.,2.,3.,4.,5.),(-4.,-2.,0.,2.,4.),(1.,)*5,(.3,-.9,1.2,-.5,.6))
def reference(f,x):
    # f is electrical track fraction measured from the pin-1 (minus) bus.
    z=[10000+100000*t*(1-t)for t in f]
    n=sum(t*v/r for t,v,r in zip(f,x,z))/(1/100000+sum(t/r for t,r in zip(f,z)))
    currents=[(v-n)/r for v,r in zip(x,z)]
    y=n-100000*sum((1-t)*i for t,i in zip(f,currents))
    w=[v-10000*i for v,i in zip(x,currents)]
    return [n,n,y,*w]
def deck(f,x):
    lines=["BMC114 parallel attenuverter mixer imposed band sources","Rplus plus 0 100k","Rfb out minus 100k",
           "Gamp 0 int plus minus 1","Ramp int 0 1e9","Eout out 0 int 0 1"]
    probes=[]
    for j,(t,v) in enumerate(zip(f,x)):
        w="minus" if t==0 else "plus" if t==1 else f"w{j}"
        lines.extend([f"Vband{j} x{j} 0 {v}",f"Rfeed{j} x{j} {w} 10k"])
        if t>0:lines.append(f"Rone{j} {w} minus {100000*t}")
        if t<1:lines.append(f"Rthree{j} {w} plus {100000*(1-t)}")
        probes.append(w)
    return lines+[".op",".end"],("minus","plus","out",*probes)
def measure():
    rows=[]
    for f,x in itertools.product(POSITIONS,DRIVES):
        w=reference(f,x);d,p=deck(f,x);g=spice(d,p);err=max(abs(a-b)for a,b in zip(w,g))
        rows.append({"electrical_fractions_from_pin1":f,"imposed_band_v":x,"actual_v":g,"expected_v":w,
                     "error_v":err,"numeric_pass":err<=LIMIT,"within_nominal_12v_rails":abs(w[2])<12})
    return {"scope":"BMC114_five_parallel_attenuverter_tracks_and_shared_differential_mixer_ideal_band_sources",
        "rows":rows,"passes":sum(x["numeric_pass"]for x in rows),"limit_v":LIMIT,
        "nominal_rail_refusals":sum(not x["within_nominal_12v_rails"]for x in rows),
        "centered_max_abs_mix_v":max(abs(q["actual_v"][2])for q in rows if q["electrical_fractions_from_pin1"]==(.5,)*5),
        "actual_diodes_TL074_output_and_pot_taper_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
