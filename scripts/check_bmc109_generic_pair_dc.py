"""Static authored NPN pair without fitted device claim, independent nodal replay."""
import itertools
import json
import math
import sys
from pathlib import Path
import numpy as np
from scipy.optimize import root
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_level_dc import spice
from scripts.check_owned_bjt_static import VT
IS=8e-15
BF=160.
BR=3.
LIMIT=1e-4
PROBES=("base","em","ca","cb")
def currents(b,c,e):
    f=IS*math.expm1(min(600,(b-e)/VT));r=IS*math.expm1(min(600,(b-c)/VT))
    return f/BF+r/BR, f-r-r/BR
def reference(rail,ctrl,f,v):
    ra=10000+2000*f;rb=12000-2000*f
    def residual(z):
        b,e,ca,cb=z
        iba,ica=currents(b,ca,e);ibb,icb=currents(0.,cb,e)
        return [(iba+b/470+(b-v)/100000)*470,
                ((e-ctrl)/22000-iba-ica-ibb-icb)*22000,
                (ica+(ca-rail)/ra)*ra,(icb+(cb-rail)/rb)*rb]
    tail=max(0,(-.6-ctrl)/22000)
    b=v*470/100470
    z=root(residual,[b,b/2-VT*math.log(max(tail,1e-8)/(2*IS)),rail-ra*tail/2,rail-rb*tail/2],tol=1e-10)
    if not np.isfinite(z.x).all()or max(abs(x)for x in residual(z.x))>1e-8:raise ValueError("Independent nodal solution did not converge")
    return z.x.tolist()
def deck(rail,ctrl,f,v):
    return ["BMC109 authored static pair",f"Vin in 0 {v}",f"Vp vp 0 {rail}",f"Vctrl ctrl 0 {ctrl}",
        "Rinput in base 100k","Rsh base 0 470",f"Ra vp ca {10000+2000*f}",f"Rb vp cb {12000-2000*f}",
        "Rtail em ctrl 22k","Qa ca base em authored","Qb cb 0 em authored",
        f".model authored NPN(IS={IS} BF={BF} BR={BR} NF=1 NR=1)",
        ".temp 27",".options tnom=27 gmin=1e-14 reltol=1e-10 abstol=1e-15 vntol=1e-12",".op",".end"]
def measure():
    rows=[]
    for rail,ctrl,f,v in itertools.product((12.,15.),(-.8,-2.,-5.,-8.),(0.,.5,1.),(-5.,0.,5.)):
        w=reference(rail,ctrl,f,v);g=spice(deck(rail,ctrl,f,v),PROBES)
        err=max(abs(x-y)for x,y in zip(w,g))
        b,e,ca,cb=g
        rows.append({"rail_v":rail,"imposed_control_v":ctrl,"trim_fraction":f,"input_v":v,
            "actual_v":g,"expected_v":w,"error_v":err,"numeric_pass":err<=LIMIT,
            "tail_a":(e-ctrl)/22000,"collector_a_v":ca,"collector_b_v":cb,
            "forward_base_collector_bias":b>ca or 0>cb})
    return {"scope":"BMC109_authored_educational_static_NPN_pair_no_fitted_2N3904_model",
        "authored_parameters":{"IS":IS,"BF":BF,"BR":BR,"NF":1,"NR":1},"rows":rows,
        "passes":sum(q["numeric_pass"]for q in rows),"limit_v":LIMIT,
        "forward_base_collector_cases":sum(q["forward_base_collector_bias"]for q in rows),
        "actual_2N3904_and_calibrated_control_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
