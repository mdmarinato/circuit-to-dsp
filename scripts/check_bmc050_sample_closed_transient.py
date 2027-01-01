"""Conditional closed-phase acquisition with independent exact first-order hold."""
import itertools
import json
import math
import sys
from hashlib import sha256
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.spice_decks import diode_probes
from scripts.check_bmc050_sample_closed_ac import TAPS,PROBES as AC_PROBES,CAP,A,conductance,deck as ac_deck
RATE=48000
PROBES=tuple(p.lower()for p in AC_PROBES)
FRAMES=19200
LIMIT=2e-5
CORNERS=((470.,0.),(1050.,100000.),(1300.,1000000.))
LOADS=((None,None),(10000.,22000.))
def stimulus():
    x=np.zeros(FRAMES)
    x[1:4801]=5.
    x[4801:9601]=1.25
    x[9601:14401]=3.75
    return x
def deck(pos,ron,slew,loads):
    raw=ac_deck(pos,ron,slew,loads)
    lines=[l for l in raw.splitlines() if l and l!=".end" and not l.startswith("Vw")]
    lines.insert(1,"Edrive vw 0 in 0 1")
    return "\n".join(lines+[".end",""])
def reference(pos,ron,slew,loads,x):
    dl,sl=loads;g=1/(1+1000*conductance(dl));b=x*A/(A+1)
    post=pos==TAPS[1]
    d0=b*g
    rth=1000*g if post else 0
    v=d0 if post else b
    rtot=ron+slew+rth;tau=CAP*rtot;dt=1/RATE
    decay=math.exp(-dt/tau);r=-math.expm1(-dt/tau)
    state=np.zeros(len(x))
    for j in range(1,len(x)):
        slope=(v[j]-v[j-1])/dt
        state[j]=decay*state[j-1]+r*v[j-1]+slope*(dt-tau*r)
    if post:
        direct=d0-rth*(d0-state)/rtot;tap=direct
    else:direct=d0;tap=b
    out=state*A/(A+1)/(1+1000*conductance(sl))
    return tau,np.column_stack([direct,tap,state,out])
def measure():
    x=stimulus();rows=[]
    for pos,(ron,slew),loads in itertools.product(TAPS,CORNERS,LOADS):
        tau,want=reference(pos,ron,slew,loads,x)
        _,_,obs=diode_probes(deck(pos,ron,slew,loads),x,RATE,PROBES,sweep=False)
        actual=np.column_stack([obs[p]for p in PROBES]);err=float(np.max(abs(actual-want)))
        rows.append({"tap_hypothesis":pos,"imposed_constant_switch_ohm":ron,"slew_track_ohm":slew,"output_loads_ohm":loads,
                     "tau_s":tau,"max_error_v":err,"actual_sha256":sha256(actual.astype("<f8").tobytes()).hexdigest(),
                     "storage_at_100ms_v":float(actual[4800,2]),"pass":err<=LIMIT})
    return {"scope":"BMC050_closed_sample_path_finite_ramp_acquisition_two_tap_hypotheses",
            "rows":rows,"passes":sum(q["pass"]for q in rows),"rate_hz":RATE,"frames_per_case":FRAMES,"limit_v":LIMIT,
            "actual_sample_tap":None,"actual_switch_closed_duration_charge_injection_and_leakage_qualified":False,
            "whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
