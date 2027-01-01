"""Bounded synthetic input: exact FOH finite ideal joined gain path."""
import json
import itertools
import sys
from hashlib import sha256
from pathlib import Path
import numpy as np
from scipy.linalg import expm
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc101_joined_ac import joined
from scripts.spice_decks import diode_probes
from scripts.check_bmc101_gain_ac import A
RATE=48000
FRAMES=4096
LIMIT=2e-5
PEAK_BOUND=.25
PROBES=("plus","out","out2","aud")
CASES=((.0,330.,2200.),(.19,4700.,47000.),(.43,22000.,220000.),(1.,0.,10000.))

def stimulus(kind):
    t=np.arange(FRAMES)/RATE
    if kind=="pulse":
        u=np.zeros(FRAMES);u[1:1000]=2e-5;u[1000:2000]=-1e-5;return u
    u=1e-5*np.sin(2*np.pi*173*t)+5e-6*np.sin(2*np.pi*1987*t);u[0]=0.;return u

def coefficients(case):
    fraction,rs,load=case
    r1=rs+100000
    r2=10000+47000/(A+1)
    p1=100000/r1
    g1=p1*A/(1+A*2200/(2200+fraction*1e6))
    g2=-(A/(A+1))*47000/r2
    k1=1/(r1*1e-7);k2=1/(r2*1e-7)
    M=np.array([[-k1,0,k1,0],[-k2*g1,-k2,k2*g1,0],[0,0,0,1],[0,0,0,0.]])
    E=expm(M/RATE)
    return E,p1,g1,g2,load/(load+1000)

def reference(case,u):
    E,p1,g1,g2,load_scale=coefficients(case)
    x=np.zeros(2);samples=[]
    for i,v in enumerate(u):
        if i:x=(E@np.array([*x,u[i-1],RATE*(v-u[i-1])]))[:2]
        plus=p1*(v-x[0]);first=g1*(v-x[0]);second=g2*(first-x[1])
        samples.append([plus,first,second,second*load_scale])
    return np.asarray(samples)

def spice(case,u):
    lines=joined(*case).splitlines()
    new="\n".join([".netlist","Edrive forced 0 in 0 1",*[s for s in lines if s and s not in (".netlist",".end")and not s.startswith("Vinput ")],".end",""])
    _,_,a=diode_probes(new,u,RATE,PROBES,sweep=False)
    return np.column_stack([a[p]for p in PROBES])

def measure():
    rows=[]
    for case,kind in itertools.product(CASES,("pulse","multitone")):
        u=stimulus(kind);want=reference(case,u);actual=spice(case,u)
        peak=float(max(np.max(abs(actual)),np.max(abs(want))))
        err=float(np.max(abs(actual-want)))
        rows.append({"case":case,"stimulus":kind,"peak_v":peak,"max_error_v":err,
                     "expected_sha256":sha256(want.astype("<f8").tobytes()).hexdigest(),
                     "actual_sha256":sha256(actual.astype("<f8").tobytes()).hexdigest(),
                     "pass":peak<=PEAK_BOUND and err<=LIMIT})
    return {"scope":"BMC101_joined_finite_ideal_FOH_transient_forced_open_diode",
            "rows":rows,"passes":sum(r["pass"]for r in rows),"rate_hz":RATE,"frames_per_case":FRAMES,
            "limit_v":LIMIT,"imposed_peak_bound_v":PEAK_BOUND,"actual_diode_conduction_qualified":False,
            "actual_capsule_TL074_and_hardware_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
