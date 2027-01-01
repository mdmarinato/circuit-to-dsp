"""Independent finite-gain complex transfer, original C1 feedback retained."""
import itertools
import json
import math
import sys
from pathlib import Path
from fractions import Fraction as F
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.spice_decks import ac_responses
from scripts.check_bmc106_ideal_stability import polynomial,classify
A=100000.
B=A/(A+1)
FREQS=(.1,.3,1.,3.,10.,30.,100.,300.,1000.,5000.)
PROFILES=((0,0,0),(0,0,.9),(.1,.1,.5),(.5,.5,.9),(.9,1.,1.),(.1,.5,.9),(1.,.5,0.))
LOADS=(10000.,100000.,1000000.)
PROBES=("pole1","pole2","bufout","resout","out")
LIMIT=1e-6
def reference(profile,load,hz):
    g1,g2,f=profile;r1=1000+500000*g1;r2=1000+500000*g2
    z1=2j*math.pi*hz*r1*1e-6;z2=2j*math.pi*hz*r2*1e-6
    k=A/(1+A/2)*(33000+100000*f)/133000
    den=(1+z1)*(1+z2)-z1*k*B*B
    p1=B*(1+z2)/den;p2=B*B/den;out=B*p2
    return [p1,p2,out,k*out,out*load/(1000+load)]
def deck(profile,load):
    g1,g2,f=profile
    w="low" if f==0 else "bufout" if f==1 else "wiper"
    lines=[".netlist","Rin in 0 100k",f"Einput bufinput 0 in bufinput {A}",
        f"R1 bufinput pole1 {1000+500000*g1}","C1 pole1 resout 1u",
        f"E1 buf1 0 pole1 buf1 {A}",f"R2 buf1 pole2 {1000+500000*g2}","C2 pole2 0 1u",
        f"E2 bufout 0 pole2 bufout {A}","Rlow low 0 33k",
        "Rfb resout minus 10k","Rg minus 0 10k",f"Eres resout 0 {w} minus {A}",
        "Rseries bufout out 1k",f"Rload out 0 {load}"]
    if f>0:lines.append(f"Rtracklow low {w} {100000*f}")
    if f<1:lines.append(f"Rtrackhigh {w} bufout {100000*(1-f)}")
    return "\n".join(lines+[".end",""])
def measure():
    cases=list(itertools.product(PROFILES,LOADS))
    for profile,l in cases:
        if classify(*polynomial(*(F(str(v))for v in profile)))!="stable":raise ValueError("Original ideal class refused")
    data=ac_responses({str(i):deck(p,l)for i,(p,l)in enumerate(cases)},FREQS,probes=PROBES)
    rows=[]
    for i,(p,l)in enumerate(cases):
        for hz,a in zip(FREQS,data[str(i)]):
            w=reference(p,l,hz);err=max(abs(g-v)for g,v in zip(a,w))
            rows.append({"electrical_profile":p,"load_ohm":l,"frequency_hz":hz,
                "actual":[[z.real,z.imag]for z in a],"expected":[[z.real,z.imag]for z in w],
                "max_complex_error_v_per_v":err,"pass":err<=LIMIT})
    return {"scope":"BMC106_stable_ideal_domain_finite_memoryless_gain_small_signal_AC_not_TL064",
            "gain":A,"probes":PROBES,"limit_v_per_v":LIMIT,"rows":rows,
            "passes":sum(q["pass"]for q in rows),"original_ideal_marginal_and_unstable_refusals_retained":31,
            "actual_TL064_LED_and_power_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
