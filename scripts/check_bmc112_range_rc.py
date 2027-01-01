"""Original fine feed capacitor response with imposed regulator voltage and load."""
import itertools
import json
import math
import sys
from pathlib import Path
from hashlib import sha256
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.spice_decks import diode_probes
RATE=192000
FRAMES=2048
LOADS=(100000/8,100000/12)
CAP=1e-8
LIMIT=2e-5
def stimulus(a,hold):
    x=np.zeros(FRAMES);x[1:hold+1]=a
    return x
def reference(x,l):
    tau=CAP/(1/10000+1/l);gain=l/(10000+l);dt=1/RATE;k=-math.expm1(-dt/tau);z=0.;out=np.zeros(len(x))
    for j in range(1,len(x)):
        slope=(x[j]-x[j-1])/dt
        z=(1-k)*z+gain*(k*x[j-1]+slope*(dt-tau*k));out[j]=z
    return out
def deck(l):
    return "\n".join([".netlist","Rfeed in fine 10k","Cfilter fine 0 10n",f"Rload fine 0 {l:.17g}",".end",""])
def measure():
    rows=[]
    for l,a,hold in itertools.product(LOADS,(1.,5.),(96,960)):
        x=stimulus(a,hold);w=reference(x,l)
        _,_,g=diode_probes(deck(l),x,RATE,("fine",),sweep=False);aout=g["fine"]
        err=float(np.max(abs(aout-w)))
        rows.append({"imposed_load_ohm":l,"imposed_regulator_pulse_v":a,"hold_samples":hold,
            "tau_seconds":CAP/(1/10000+1/l),"max_error_v":err,"numeric_pass":err<=LIMIT,
            "trace_sha256":sha256(aout.astype("<f8").tobytes()).hexdigest()})
    return {"scope":"BMC112_fine_feed_RC_imposed_regulator_pulse_and_bank_load",
        "rows":rows,"passes":sum(q["numeric_pass"]for q in rows),"rate_hz":RATE,"frames_per_case":FRAMES,"limit_v":LIMIT,
        "actual_78L05_response_range_switch_and_mux_dynamics_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
