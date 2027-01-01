"""Independent static idealized silicon-junction reference, not a fitted 1N4148."""
import itertools
import json
import math
import sys
from pathlib import Path
from scipy.optimize import brentq
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from circuit2dsp.diodes import MODELS,THERMAL_V
from scripts.check_bmc107_forced_logic import PROBES,decisions
from scripts.check_bmc054_level_dc import spice
IS,N=MODELS["dsi"]
LIMIT=2e-5
def current(v):return IS*math.expm1(min(600.,v/(N*THERMAL_V)))
def reference(rail,a,b):
    def solve(f):return brentq(f,-2*rail,2*rail,xtol=1e-12)
    both=solve(lambda v:(v-rail)/100000+current(v-a)+current(v-b))
    none=solve(lambda v:(v+rail)/100000-current(a-v)-current(b-v))
    def on(raw):
        # Between diode and two 100 k resistors: current = intermediate node / 200 k.
        v=solve(lambda v:v/200000-current(raw-v))
        return v/2
    def off(raw):return solve(lambda v:v/10000+(v-rail)/100000-current(raw-v))
    return [both,on(a),off(b),on(b),off(a),none]
def deck(rail,a,b):
    lines=["BMC107 generic silicon diode logic",f"Vp vp 0 {rail}",f"Vn vn 0 {-rail}",f"Va a 0 {a}",f"Vb b 0 {b}",
        "Rboth vp both 100k","Db1 both a ds","Db2 both b ds","Rnone none vn 100k","Dn1 a none ds","Dn2 b none ds"]
    for name,own,other in (("one","a","b"),("two","b","a")):
        lines += [f"D{name}p {own} {name}d ds",f"R{name}feed {name}d {name}p 100k",
            f"R{name}pos {name}p 0 100k",f"D{name}n {other} {name}n ds",f"R{name}pull vp {name}n 100k",f"R{name}shunt {name}n 0 10k"]
    return lines+[f".model ds D(IS={IS} N={N})",".temp 27",".options tnom=27 gmin=1e-15 reltol=1e-10 abstol=1e-14 vntol=1e-10",".op",".end"]
def measure():
    rows=[]
    # Added weak raw-level holdouts expose logic margins, not an assumed comparator swing.
    for rail,word,mag in itertools.product((12.,15.),itertools.product((-1,1),repeat=2),((.02,.03),(.1,.12),(.6,.65),(.9,.9))):
        a,b=[rail*m*s for m,s in zip(mag,word)]
        w=reference(rail,a,b);g=spice(deck(rail,a,b),PROBES);err=max(abs(x-y)for x,y in zip(g,w))
        hi=[s>0 for s in word];target=[hi[0]and hi[1],hi[0]and not hi[1],hi[1]and not hi[0],not(hi[0]or hi[1])]
        rows.append({"rail_v":rail,"raw_v":[a,b],"actual_v":g,"expected_v":w,"numeric_pass":err<=LIMIT,
            "max_error_v":err,"expected_truth":target,"actual_decisions":decisions(g),"logic_pass":decisions(g)==target})
    return {"scope":"BMC107_generic_static_Shockley_junction_and_imposed_raw_outputs",
        "IS_A":IS,"emission":N,"temperature_c":27,"rows":rows,"numerical_passes":sum(q["numeric_pass"]for q in rows),
        "logic_passes":sum(q["logic_pass"]for q in rows),"limit_v":LIMIT,
        "actual_1N4148_breakdown_capacitance_and_amplifier_swing_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
