"""Conditional shared G/T input node, both source threshold alternatives preserved."""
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
FRAMES=1024
R=100000.
C=1e-8
LIMIT=3e-5
RS=(0.,1000.,10000.)
CASES=[("G_only",rg,None)for rg in RS]+[("T_only",None,rt)for rt in RS]+[("both",rg,rt)for rg,rt in itertools.product(RS,RS)]
def stimulus(a):
    x=np.zeros(FRAMES);x[1:161]=a;x[250:500]=-a*.25
    return x
def reference(x,mode,rg,rt):
    if rt is None:base=np.zeros_like(x);rnode=R
    else:
        base=.4*x*R/(R+rt);rnode=R*rt/(R+rt)
    if rg is None or rnode==0:return base
    total=rg+rnode;tau=total*C;dt=1/RATE;k=-math.expm1(-dt/tau)
    signal=x-base;state=0.;out=base.copy()
    for j in range(1,len(x)):
        slope=(signal[j]-signal[j-1])/dt
        state=(1-k)*state+k*signal[j-1]+slope*(dt-tau*k)
        out[j]+=rnode/total*(signal[j]-state)
    return out
def deck(mode,rg,rt):
    d=[".netlist","Rsense sense 0 100k","Vp vp 0 DC 12","Rtop vp th 100k","Rbottom th 0 1k"]
    if rg is not None:
        if rg:d.extend([f"Rg in g {rg}","Cg g sense 10n"])
        else:d.append("Cg in sense 10n")
    if rt is not None:
        if rt:d.extend(["Et t 0 in 0 0.4",f"Rt t sense {rt}"])
        else:d.append("Et sense 0 in 0 0.4")
    return "\n".join(d+[".end",""])
def measure():
    rows=[]
    for (mode,rg,rt),amp in itertools.product(CASES,(1.,5.)):
        x=stimulus(amp);w=reference(x,mode,rg,rt)
        _,_,g=diode_probes(deck(mode,rg,rt),x,RATE,("sense","th"),sweep=False)
        a=g["sense"];e=float(np.max(abs(a-w)))
        above_prose=a>.012;above_drawn=a>g["th"]
        rows.append({"mode":mode,"imposed_G_source_ohm":rg,"imposed_T_source_ohm":rt,"amplitude_v":amp,"max_error_v":e,"numeric_pass":e<=LIMIT,
                     "above_prose_0_012v_samples":int(np.count_nonzero(above_prose)),"above_drawn_threshold_samples":int(np.count_nonzero(above_drawn)),
                     "threshold_decision_disagreements":int(np.count_nonzero(above_prose!=above_drawn)),
                     "trace_sha256":sha256(a.astype("<f8").tobytes()).hexdigest()})
    return {"scope":"BMC070_source_shared_trigger_node_imposed_G_only_T_only_both",
            "rows":rows,"passes":sum(q["numeric_pass"]for q in rows),"frames_per_case":FRAMES,"rate_hz":RATE,"limit_v":LIMIT,
            "source_threshold_alternative_disagreements":sum(q["threshold_decision_disagreements"]for q in rows),
            "actual_unpatched_floating_contacts_source_impedance_and_comparator_timing_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
