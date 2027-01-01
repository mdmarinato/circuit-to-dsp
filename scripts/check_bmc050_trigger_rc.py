"""Original trigger RC driven by imposed finite gate edges, no switch clamp."""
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
RATE=1000000
FRAMES=12000
R=100000.
C=.01e-6
LIMIT=2e-5
RISES=(10,100,1000)
HOLDS=(250,2000)
AMPLITUDES=(2.5,5.)
def stimulus(rise,hold,amplitude):
    signal=np.zeros(FRAMES);start=100
    signal[start:start+rise+1]=np.linspace(0,amplitude,rise+1)
    k=start+rise
    signal[k:k+hold+1]=amplitude
    k+=hold
    signal[k:k+rise+1]=np.linspace(amplitude,0,rise+1)
    return signal
def reference(signal,cap=C):
    dt=1/RATE;tau=R*cap;decay=math.exp(-dt/tau);rise=-math.expm1(-dt/tau)
    output=np.zeros(len(signal))
    for j in range(1,len(signal)):
        slope=(signal[j]-signal[j-1])/dt
        output[j]=decay*output[j-1]+slope*tau*rise
    return output
def deck(cap=C):
    return f".netlist\nCcouple in control {cap:.17g}\nRreturn control 0 100k\n.end\n"
def measure():
    rows=[]
    for rise,hold,amp in itertools.product(RISES,HOLDS,AMPLITUDES):
        x=stimulus(rise,hold,amp);want=reference(x)
        _,_,obs=diode_probes(deck(),x,RATE,("control",),sweep=False)
        actual=obs["control"];err=float(np.max(abs(actual-want)))
        rows.append({"rise_fall_frames":rise,"hold_frames":hold,"forced_gate_amplitude_v":amp,
                     "max_error_v":err,"positive_peak_v":float(np.max(actual)),"negative_peak_v":float(np.min(actual)),
                     "actual_sha256":sha256(actual.astype("<f8").tobytes()).hexdigest(),"pass":err<=LIMIT})
    x=stimulus(100,2000,5.)
    _,_,obs=diode_probes(deck(C/2),x,RATE,("control",),sweep=False)
    mutation=float(np.max(abs(obs["control"]-reference(x))))
    return {"scope":"BMC050_original_trigger_100k_0_01u_highpass_imposed_gate_voltage_no_CD4066_clamp",
            "rows":rows,"passes":sum(q["pass"]for q in rows),"rate_hz":RATE,"frames_per_case":FRAMES,
            "tau_s":R*C,"limit_v":LIMIT,"halved_cap_mutant_error_v":mutation,
            "negative_release_is_conditional_not_permitted_CD4066_input_claim":True,
            "actual_switch_threshold_clamp_and_trigger_duration_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
