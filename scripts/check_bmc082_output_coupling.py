"""Output-coupling transient under forced negative full-wave drive; capacitor bias warning."""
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
FRAMES=9600
CAP=10e-6
LIMIT=2e-5
LOADS=(10000.,100000.)
FREQS=(100.,1000.)
AMPS=(.5,1.)
PROBES=("coupled","out")
def stimulus(amp,hz):
    t=np.arange(FRAMES)/RATE
    base=amp*4*abs(((hz*t+.25)%1)-.5)-amp
    return -1.65*np.abs(base)
def reference(x,load):
    dt=1/RATE;tau=CAP*(1000+load);decay=math.exp(-dt/tau);rise=-math.expm1(-dt/tau)
    vcap=np.zeros(len(x))
    for j in range(1,len(x)):
        slope=(x[j]-x[j-1])/dt
        vcap[j]=decay*vcap[j-1]+rise*x[j-1]+slope*(dt-tau*rise)
    coupled=x-vcap
    return np.column_stack([coupled,coupled*load/(1000+load),vcap])
def deck(load):
    return "\n".join([".netlist","Cout in coupled 10u","Rser coupled out 1k",f"Rload out 0 {load}",".end",""])
def measure():
    rows=[]
    for amp,hz,load in itertools.product(AMPS,FREQS,LOADS):
        x=stimulus(amp,hz);want=reference(x,load)
        _,_,obs=diode_probes(deck(load),x,RATE,PROBES,sweep=False)
        actual=np.column_stack([obs["coupled"],obs["out"],x-obs["coupled"]])
        err=float(np.max(abs(actual-want)))
        rows.append({"forced_triangle_amplitude_v":amp,"triangle_frequency_hz":hz,"output_load_ohm":load,
                     "max_error_v":err,"min_drawn_positive_to_negative_cap_voltage_v":float(np.min(actual[:,2])),
                     "tail_mean_cap_voltage_v":float(np.mean(actual[-2400:,2])),
                     "trace_sha256":sha256(actual.astype("<f8").tobytes()).hexdigest(),"pass":err<=LIMIT})
    return {"scope":"BMC082_output_coupling_with_imposed_negative_full_wave_core_voltage",
            "rows":rows,"passes":sum(q["pass"]for q in rows),"limit_v":LIMIT,"rate_hz":RATE,"frames_per_case":FRAMES,
            "negative_drawn_polarity_observed_count":sum(q["tail_mean_cap_voltage_v"]<0 for q in rows),
            "actual_capacitor_polarity_bias_and_safety_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
