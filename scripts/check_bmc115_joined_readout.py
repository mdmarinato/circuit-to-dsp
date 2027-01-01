"""Joined incremental ladder and source readout loading, feedback still open."""
import itertools
import json
import sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc115_linearized_ladder import CAP,RESISTANCE_PAIRS,DRIVES,deck as ladder_deck,PROBES as LADDER
from scripts.check_bmc115_readout import A,deck as readout_deck,reference as readout_ref,PROBES as READOUT
from scripts.spice_decks import ac_responses
LOADS=((1000.,100000.),(100000.,1000.))
FREQS=(10,20,100,500,1000,5000,10000,20000)
LIMIT=1e-6
PROBES=(*LADDER,*READOUT)
def reference(res,drive,loads,hz):
    m=np.zeros((8,8),complex);b=np.zeros(8,complex)
    for k,(r,v)in enumerate(zip(res,drive)):
        off=4*k;g=1/r;m[off,off]+=g/3
        for j in range(off,off+3):
            m[j,j]+=g;m[j+1,j+1]+=g;m[j,j+1]-=g;m[j+1,j]-=g
        m[off+3,off+3]+=g;b[off+3]+=g*v
    yc=2j*np.pi*hz*CAP
    for i in range(4):
        j=i+4;m[i,i]+=yc;m[j,j]+=yc;m[i,j]-=yc;m[j,i]-=yc
    z=10000+1/(2j*np.pi*hz*10e-6)
    # Derive two input currents under exact stipulated finite open-loop gain.
    for col,stim in ((0,(1.,0.)),(4,(0.,1.))):
        p,y,*_=readout_ref(stim,(0.,0.),loads,.5,hz)
        minus=p-y/A
        m[0,col]+=(stim[0]-minus)/z
        m[4,col]+=(stim[1]-p)/z
    v=np.linalg.solve(m,b)
    q=readout_ref((v[0],v[4]),(0.,0.),loads,.5,hz)
    return np.concatenate((v,q))
def deck(res,drive,loads):
    lines=[s for s in ladder_deck(res,drive,10000.).splitlines()if s!=".end"and not s.startswith("Rload")]
    for row in readout_deck((0.,0.),(0.,0.),loads,.5).splitlines()[1:]:
        if row==".end"or row.startswith(("Vm ","Vp ")):continue
        label,*tokens=row.split()
        lines.append(" ".join([label[0]+"read"+label[1:],*["l1"if t=="vm"else"r1"if t=="vp"else t for t in tokens]]))
    return "\n".join(lines+[".end",""])
def measure():
    configs=list(itertools.product(RESISTANCE_PAIRS,DRIVES,LOADS))
    data=ac_responses({str(i):deck(*c)for i,c in enumerate(configs)},FREQS,probes=PROBES)
    rows=[]
    for i,(res,d,l)in enumerate(configs):
        for hz,a in zip(FREQS,data[str(i)]):
            w=reference(res,d,l,hz);err=float(max(abs(np.asarray(a)-w)))
            rows.append({"imposed_diode_resistance_ohm":res,"imposed_collector_drive":d,"imposed_output_loads_ohm":l,"hz":hz,
                "actual":[[z.real,z.imag]for z in a],"expected":[[z.real,z.imag]for z in w],"max_error":err,"numeric_pass":err<=LIMIT})
    return {"scope":"BMC115_joined_incremental_ladder_loaded_by_source_differential_readout",
        "probes":PROBES,"rows":rows,"passes":sum(q["numeric_pass"]for q in rows),"limit_v_per_v":LIMIT,
        "actual_bias_diode_law_and_return_loop_stability_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
