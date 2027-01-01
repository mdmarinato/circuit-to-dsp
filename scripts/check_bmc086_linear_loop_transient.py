"""Offline PWL replay of the bounded ideal closed loop and exact FOH state oracle."""
import itertools
import json
import sys
from hashlib import sha256
from pathlib import Path

import numpy as np
from scipy.linalg import expm

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.spice_decks import diode_probes
from scripts.check_bmc086_closed_linear_loop import deck,PROBES,LOAD,A
from scripts.check_bmc086_linear_loop_poles import parameters,state_matrix

PRIOR="cc921cd762f9a500d97c14c9d1ce3ad95c1012a7e08de41953b018123481c959"
GRAPH="91eeb65304607860111c6c9026d4fede858aa6ed552720eb4f555df32bc27abf"
RATE=192000
FRAMES=8192
FRACTIONS=(0.,.5,1.)
LIMIT=2e-5


def stimulus():
    # Engineering PWL sequence, not music. Smooth ramps and independent holds.
    return np.interp(np.arange(FRAMES),[0,256,1024,1220,2048,2300,3500,4096,6144,8191],
                     [0.,.1,.1,-.08,-.08,.04,.04,0.,0.,0.])


def transient_deck(r,f,*,mutant=False):
    rows=[l for l in deck(r,f,mutant=mutant).splitlines()if not l.startswith("Vinput") and l]
    rows=[l.replace("Rinput input minusin","Rinput in minusin")for l in rows]
    return "\n".join(rows+[""])


def reference(r,f,signal):
    zr,y0,y1,tau,g,t_out,k=parameters(r,f)
    matrix=np.zeros((8,8))
    matrix[:6,:6]=state_matrix(r,f)
    matrix[0,6]=-A/(470000*y1)
    matrix[6,7]=1.
    update=expm(matrix/RATE)
    state=np.zeros(6);out=[]
    for i,u in enumerate(signal):
        if i:
            slope=(u-signal[i-1])*RATE
            state=(update@np.r_[state,signal[i-1],slope])[:6]
        previous=state[0]
        for j in range(1,5):
            previous=g*(previous-state[j])
        raw=k*(previous-state[5])
        inv=-state[0]/A
        wiper=(raw*f*470000+inv*(zr-470000))/zr
        out.append([state[0],wiper,raw,raw*LOAD/(1000+LOAD)])
    return np.asarray(out)


def measure():
    for name,digest in (("bmc086-linear-loop-poles-780.json",PRIOR),("bmc086-diode-columns-775.json",GRAPH)):
        if sha256((ROOT/"database/source-revision-audits"/name).read_bytes()).hexdigest()!=digest:
            raise ValueError("Prior bounded receipt differs")
    rows=json.loads((ROOT/"database/source-revision-audits/bmc086-diode-columns-775.json").read_text())["rows"]
    possible=sorted(set(x["segment_resistance_ohm"]for x in rows if x.get("pass_all")is True))
    picked=[possible[0],possible[len(possible)//2],possible[-1]]
    signal=stimulus();results=[]
    for r,f in itertools.product(picked,FRACTIONS):
        _,_,a=diode_probes(transient_deck(r,f),signal,RATE,PROBES,sweep=False)
        actual=np.column_stack([a[p]for p in PROBES]);want=reference(r,f,signal)
        err=float(np.max(abs(actual-want)))
        results.append({"imposed_incremental_resistance_ohm":r,"resonance_fraction":f,
                        "actual_trace_sha256":sha256(actual.astype("<f8").tobytes()).hexdigest(),
                        "max_error_v":err,"max_output_v":float(max(abs(actual[:,-1]))),
                        "pass":err<=LIMIT})
    _,_,m=diode_probes(transient_deck(picked[1],1.,mutant=True),signal,RATE,PROBES,sweep=False)
    error=float(np.max(abs(np.column_stack([m[p]for p in PROBES])-reference(picked[1],1.,signal))))
    if error<=LIMIT:raise ValueError("Wrong feedback pickoff escaped transient guard")
    return {"scope":"BMC086_bounded_ideal_loop_offline_PWL_FOH_transient",
            "prior_pole_receipt_sha256":PRIOR,"prior_graph_receipt_sha256":GRAPH,
            "prior_refused_bias_conditions_retained":50,"rate_hz":RATE,"frames_per_case":FRAMES,
            "limit_v":LIMIT,"rows":results,"passes":sum(r["pass"]for r in results),
            "wrong_pickoff_mutant_error_v":error,"actual_diode_saturation_and_physical_loop_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
