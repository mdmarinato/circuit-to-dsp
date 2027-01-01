"""Conditional static bounded-amplifier and generic-junction selector, including ties."""
import itertools
import json
import math
import sys
import subprocess
from pathlib import Path
from scipy.optimize import brentq
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from circuit2dsp.diodes import MODELS,THERMAL_V
from scripts.check_bmc054_level_dc import spice
A=100000.
IS,N=MODELS["dsi"]
RAIL=12.
LIMIT=2e-5
PAIRS=((-8.,-5.),(-5.,-8.),(-5.,5.),(5.,-5.),(2.,5.),(5.,2.),(-8.,-8.),(-2.,-2.),(0.,0.),(2.,2.),(8.,8.))
LOADS=(10000.,100000.,1000000.)
PROBES=("node","rawa","rawb","out")
def bounded(v):return min(RAIL,max(-RAIL,v))
def current(v):return IS*math.expm1(min(600,v/(N*THERMAL_V)))
def reference(a,b,kind,l):
    high=kind=="HIGH"
    def raw(v,x):return bounded(A*(v-x))
    def residual(x):
        r=[raw(v,x)for v in (a,b)]
        diode=sum(current(y-x)for y in r)if high else -sum(current(x-y)for y in r)
        pull=(-RAIL if high else RAIL)
        return (x-pull)/100000+x/(1000+l)-diode
    x=brentq(residual,-RAIL-1,RAIL+1,xtol=1e-13)
    return [x,raw(a,x),raw(b,x),x*l/(1000+l)]
def deck(a,b,kind,l):
    high=kind=="HIGH"
    lines=["BMC113 conditional bounded memoryless selector",f"Va a 0 {a}",f"Vb b 0 {b}",
        f"Vpull pull 0 {-RAIL if high else RAIL}","Rpull pull node 100k",
        "Rseries node out 1k",f"Rload out 0 {l}"]
    for label in ("a","b"):
        lines.append(f"B{label} raw{label} 0 V=min(max({A}*(v({label})-v(node)),-{RAIL}),{RAIL})")
        lines.append(f"D{label} "+(f"raw{label} node"if high else f"node raw{label}")+" ds")
    return lines+[f".model ds D(IS={IS} N={N})",".temp 27",".options tnom=27 gmin=1e-15 reltol=1e-10 abstol=1e-14 vntol=1e-10",".op",".end"]
def measure():
    rows=[]
    for (a,b),kind,l in itertools.product(PAIRS,("HIGH","LOW"),LOADS):
        w=reference(a,b,kind,l)
        try:g=spice(deck(a,b,kind,l),PROBES)
        except subprocess.CalledProcessError as e:
            if "Missing exact real DC point"not in e.stderr:raise
            rows.append({"input_v":[a,b],"selector":kind,"load_ohm":l,"expected_v":w,"actual_v":None,
                "numeric_pass":False,"status":"missing_exact_real_DC_point","exact_input_tie":a==b})
            continue
        err=max(abs(x-y)for x,y in zip(w,g))
        rows.append({"input_v":[a,b],"selector":kind,"load_ohm":l,"actual_v":g,"expected_v":w,
            "max_error_v":err,"node_and_output_error_v":max(abs(g[0]-w[0]),abs(g[-1]-w[-1])),"numeric_pass":err<=LIMIT,"status":"measured",
            "deviation_from_nominal_ideal_selector_v":abs(g[3]-(max(a,b)if kind=="HIGH"else min(a,b))),
            "exact_input_tie":a==b,"raw_amplifier_at_bound_count":sum(abs(x)>=RAIL-1e-7 for x in g[1:3])})
    return {"scope":"BMC113_generic_static_Shockley_and_explicit_rail_bounded_memoryless_selector",
        "gain":A,"generic_IS_A":IS,"generic_N":N,"imposed_amplifier_bounds_v":[-RAIL,RAIL],
        "rows":rows,"passes":sum(q["numeric_pass"]for q in rows),"limit_v":LIMIT,
        "exact_tie_cases":sum(q["exact_input_tie"]for q in rows),"missing_exact_DC_points":sum(q["status"]!="measured"for q in rows),"prior_selector_branch_refusals_retained":12,
        "actual_TL074_1N4148_saturation_recovery_and_load_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
