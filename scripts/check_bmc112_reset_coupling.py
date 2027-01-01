"""Original reset AC coupling and passive comparator threshold, imposed drive."""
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
RATE=48000
FRAMES=4096
CAP=1e-8
R=100000.
LIMIT=2e-5
def stimulus(amp,hold):
    x=np.zeros(FRAMES);x[1:hold+1]=amp
    return x
def reference(x,rs):
    tau=CAP*(R+rs);dt=1/RATE;k=-math.expm1(-dt/tau);vc=0.;out=np.zeros(len(x))
    for j in range(1,len(x)):
        slope=(x[j]-x[j-1])/dt
        vc=(1-k)*vc+k*x[j-1]+slope*(dt-tau*k)
        out[j]=(x[j]-vc)*R/(R+rs)
    return out
def deck(rs):
    extra=["Rsrc in drive "+str(rs),"C1 drive coupled 10n"]if rs else ["C1 in coupled 10n"]
    return "\n".join([".netlist",*extra,"Rreturn coupled 0 100k","Vp vp 0 DC 12","Rth vp thresh 100k","Rg thresh 0 1k",".end",""])
def measure():
    rows=[]
    for amp,hold,rs in itertools.product((1.,5.),(48,480),(0.,1000.)):
        x=stimulus(amp,hold);w=reference(x,rs)
        _,_,g=diode_probes(deck(rs),x,RATE,("coupled","thresh"),sweep=False)
        a=g["coupled"];t=g["thresh"];err=float(max(np.max(abs(a-w)),np.max(abs(t-12/101))))
        rows.append({"imposed_pulse_v":amp,"hold_samples":hold,"source_ohm":rs,"max_error_v":err,
            "max_negative_reset_input_v":float(np.min(a)),"positive_above_threshold_samples":int(np.count_nonzero(a>t)),
            "trace_sha256":sha256(a.astype("<f8").tobytes()).hexdigest(),"numeric_pass":err<=LIMIT})
    return {"scope":"BMC112_passive_reset_AC_coupling_and_literal_threshold_not_actual_pulse_logic",
        "rows":rows,"passes":sum(q["numeric_pass"]for q in rows),"rate_hz":RATE,"frames_per_case":FRAMES,
        "limit_v":LIMIT,"nominal_threshold_v":12/101,"source_nominal_threshold_v":.12,
        "actual_comparator_delay_and_CMOS_reset_pulse_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
