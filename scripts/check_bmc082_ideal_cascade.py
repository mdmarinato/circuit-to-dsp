"""Four visible ideal rectifier stages plus original capacitors and all normal masks."""
import itertools
import json
import sys
from hashlib import sha256
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.spice_decks import diode_probes
RATE=48000
FRAMES=2048
SUBSTEPS=16
CAP=10e-6
RIN=1/(1/100000+1/200000)
ROUT=1000.
LOADS=(10000.,22000.,47000.,100000.)
SCALES=(1.,-.75,.5,-.5)
MASKS=tuple(itertools.product((False,True),repeat=3))
PROBES=tuple(f"out{i}"for i in range(4))
LIMIT=2e-5
def stimulus():
    t=np.arange(FRAMES)/RATE
    return .2*(4*abs(((150*t+.25)%1)-.5)-1)
def evaluate(z,v,mask):
    xi=np.empty(4);out=np.empty(4);deriv=np.empty(8)
    for i in range(4):
        tip=out[i-1] if i and mask[i-1] else SCALES[i]*v
        xi[i]=tip-z[i]
        core=-1.65*abs(xi[i]);mid=core-z[i+4]
        conductance=1/ROUT+1/LOADS[i]
        rhs=mid/ROUT
        if i<3 and mask[i]:
            conductance+=1/RIN;rhs+=z[i+1]/RIN
        out[i]=rhs/conductance
        deriv[i]=xi[i]/(RIN*CAP);deriv[i+4]=(mid-out[i])/(ROUT*CAP)
    return deriv,out
def reference(x,mask):
    z=np.zeros(8);out=[evaluate(z,x[0],mask)[1]];dt=1/(RATE*SUBSTEPS)
    for n in range(1,len(x)):
        dv=(x[n]-x[n-1])/SUBSTEPS
        for k in range(SUBSTEPS):
            v=x[n-1]+k*dv
            a=evaluate(z,v,mask)[0];b=evaluate(z+dt*a/2,v+dv/2,mask)[0]
            c=evaluate(z+dt*b/2,v+dv/2,mask)[0];d=evaluate(z+dt*c,v+dv,mask)[0]
            z+=dt*(a+2*b+2*c+d)/6
        out.append(evaluate(z,x[n],mask)[1])
    return np.asarray(out)
def deck(mask):
    lines=[".netlist"]
    for i in range(4):
        if i and mask[i-1]:lines.append(f"Vnormal{i} out{i-1} tip{i} 0")
        else:lines.append(f"Eext{i} tip{i} 0 in 0 {SCALES[i]}")
        lines += [f"Cin{i} tip{i} coupled{i} 10u",f"RinA{i} coupled{i} 0 100k",f"RinB{i} coupled{i} 0 200k",
                  f"Brect{i} core{i} 0 V=-1.65*abs(V(coupled{i}))",f"Cout{i} core{i} mid{i} 10u",
                  f"Rser{i} mid{i} out{i} 1k",f"Rload{i} out{i} 0 {LOADS[i]}"]
    return "\n".join(lines+[".end",""])
def measure():
    x=stimulus();rows=[]
    for mask in MASKS:
        w=reference(x,mask)
        _,_,obs=diode_probes(deck(mask),x,RATE,PROBES,sweep=False)
        actual=np.column_stack([obs[p]for p in PROBES])
        err=float(np.max(abs(actual-w)))
        rows.append({"normal_contact_mask":mask,"max_error_v":err,"trace_sha256":sha256(actual.astype("<f8").tobytes()).hexdigest(),
                     "peak_outputs_v":np.max(abs(actual),axis=0).tolist(),"pass":err<=LIMIT})
    return {"scope":"BMC082_four_conditional_ideal_rectifiers_with_coupling_and_all_imposed_normal_masks",
            "rows":rows,"passes":sum(q["pass"]for q in rows),"rate_hz":RATE,"frames_per_case":FRAMES,
            "RK4_substeps_per_frame":SUBSTEPS,"output_loads_ohm":LOADS,"limit_v":LIMIT,
            "actual_diode_opamp_jack_and_coupling_bias_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
