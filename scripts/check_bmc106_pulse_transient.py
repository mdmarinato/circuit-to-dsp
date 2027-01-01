"""Independent capacitor-state exact PWL propagation for stable conditional profiles."""
import json
import sys
from pathlib import Path
from hashlib import sha256
import numpy as np
from scipy.linalg import expm
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc106_finite_ac import A,B,PROBES,deck
from scripts.spice_decks import diode_probes
RATE=48000
FRAMES=9600
LIMIT=2e-5
PROFILES=((0,0,0),(0,0,.99),(.02,.02,.8),(.02,.07,1.),(.5,.5,.9),(1.,.5,0.))
def stimulus():
    frames=np.arange(FRAMES)
    return np.interp(frames,[0,48,1440,1600,3200,3500,4800,5000,FRAMES-1],[0,.2,.2,-.15,-.15,0,0,.1,0])
def reference(inputs,p,load):
    g1,g2,f=p;t1=(1000+500000*g1)*1e-6;t2=(1000+500000*g2)*1e-6
    k=A/(1+A/2)*(33000+100000*f)/133000
    # z0 is voltage across C1, z1 the voltage across C2.
    M=np.array([[-1/t1,-k*B/t1,B/t1,0.],[B/t2,(B*B*k-1)/t2,0.,0.],
                [0.,0.,0.,1.],[0.,0.,0.,0.]])
    U=expm(M/RATE);z=np.zeros(2);rows=np.zeros((len(inputs),len(PROBES)))
    for j in range(1,len(inputs)):
        z=U[:2,:2]@z+U[:2,2]*inputs[j-1]+U[:2,3]*(inputs[j]-inputs[j-1])*RATE
        p2=z[1];p1=z[0]+k*B*p2;out=B*p2
        rows[j]=[p1,p2,out,k*out,out*load/(1000+load)]
    return rows
def measure():
    x=stimulus();rows=[]
    for p in PROFILES:
        load=100000.;want=reference(x,p,load)
        _,_,obs=diode_probes(deck(p,load),x,RATE,PROBES,sweep=False)
        got=np.column_stack([obs[node]for node in PROBES])
        err=float(np.max(abs(got-want)))
        rows.append({"profile":p,"load_ohm":load,"max_error_v":err,"max_abs_v":float(np.max(abs(got))),
            "trace_sha256":sha256(got.astype("<f8").tobytes()).hexdigest(),"pass":err<=LIMIT})
    return {"scope":"BMC106_exact_PWL_capacitor_state_replay_stable_conditional_memoryless_gain",
        "rows":rows,"passes":sum(q["pass"]for q in rows),"limit_v":LIMIT,"rate_hz":RATE,"frames_per_case":FRAMES,
        "probes":PROBES,"original_ideal_refusals_retained":31,
        "actual_TL064_slew_and_LED_and_rails_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
