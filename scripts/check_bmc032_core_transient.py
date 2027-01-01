"""Independent exact FOH state-space vs ngspice original visible bandpass core."""
import argparse
import itertools
import json
import sys
from hashlib import sha256
from pathlib import Path
import numpy as np
from scipy.linalg import expm
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc032_intake import pinned
from scripts.check_bmc032_dual_gang import deck,parameters,PROBES
from scripts.spice_decks import diode_probes
RATE=192000
FRAMES=8192
PAIRS=((.01,.01),(.25,.9),(.5,.4))
RES=(0.,.5,1.)
LIMIT=2e-5
def stimulus(kind):
    t=np.arange(FRAMES)/RATE
    if kind=="pulse":
        u=np.zeros(FRAMES);u[1:1200]=.05;u[1200:2400]=-.025;return u
    x=.018*np.sin(2*np.pi*91*t)+.013*np.sin(2*np.pi*733*t)+.009*np.sin(2*np.pi*4111*t)
    x[0]=0.;return x
def transient_deck(pair,res,mutant=False):
    lines=deck(pair,res,mutant).splitlines()
    return "\n".join([".netlist","Edrive dry 0 in 0 1",*[s for s in lines if s and s not in (".netlist",".end")and not s.startswith("Vdry ")],".end",""])
def reference(pair,res,u):
    alpha,beta,kb,kl,_,_=parameters(pair,res)
    M=np.array([[-beta*kb,kb,-alpha*kb,0.],[-kl,0.,0.,0.],[0.,0.,0.,1.],[0.,0.,0.,0.]])
    E=expm(M/RATE);x=np.zeros(2);samples=[]
    for i,v in enumerate(u):
        if i:
            state=np.array([*x,u[i-1],RATE*(v-u[i-1])])
            x=(E@state)[:2]
        bp,lp=x;plus=(alpha*v+beta*bp)/2;diff=2*plus-lp
        samples.append([plus,diff,bp,lp])
    return np.asarray(samples)
def measure(directory):
    d=pinned(directory);rows=[]
    for pair,res,kind in itertools.product(PAIRS,RES,("pulse","multitone")):
        u=stimulus(kind)
        _,_,a=diode_probes(transient_deck(pair,res),u,RATE,PROBES,sweep=False)
        actual=np.column_stack([a[p]for p in PROBES]);want=reference(pair,res,u)
        err=float(np.max(abs(actual-want)))
        rows.append({"forced_gang_pair":pair,"resonance_electrical_fraction":res,"stimulus":kind,"frames":FRAMES,
                     "actual_trace_sha256":sha256(actual.astype("<f8").tobytes()).hexdigest(),
                     "max_error_v":err,"peak_internal_v":float(np.max(abs(actual))),"pass":err<=LIMIT})
    u=stimulus("pulse");pair=(.25,.9);res=.5
    _,_,a=diode_probes(transient_deck(pair,res,True),u,RATE,PROBES,sweep=False)
    mutation=float(np.max(abs(np.column_stack([a[p]for p in PROBES])-reference(pair,res,u))))
    if mutation<=LIMIT:raise ValueError("Wrong gang equality escaped")
    return {"scope":"BMC032_conditional_core_FOH_transient_independent_state_space",
            "source_sha256":sha256(d["documentation.pdf"]).hexdigest(),"rows":rows,"passes":sum(r["pass"]for r in rows),
            "frames_per_case":FRAMES,"rate_hz":RATE,"limit_v":LIMIT,"wrong_gang_mutation_error_v":mutation,
            "actual_part_dynamics_and_loop_stability_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
