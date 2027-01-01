"""Independent linearized capacitor-state FOH versus authored nonlinear SPICE."""
import json
import math
import sys
from hashlib import sha256
from pathlib import Path
import numpy as np
from scipy.linalg import expm
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc109_generic_pair_dc import IS,BF,BR,VT,reference as dc_reference
from scripts.check_bmc109_generic_pair_ac import A,PROBES,deck
from scripts.spice_decks import diode_probes
RATE=48000
FRAMES=4096
LIMIT=2e-5
PROFILES=((12.,-2.,.5),(15.,-5.,.5),(12.,-5.,0.))
AMPS=(.001,.01)
def stimulus(amp):
    t=np.arange(FRAMES)
    return amp*np.interp(t,[0,16,640,656,1280,1296,2200,2216,FRAMES-1],[0,1,1,-.7,-.7,0,0,.3,0])
def coefficients(profile):
    rail,ctrl,f=profile;b,e,ca,cb=dc_reference(rail,ctrl,f,0)
    idx={n:i for i,n in enumerate(PROBES)}
    M=np.zeros((11,11));Y=np.zeros((11,3))
    def linear(a,b,g):
        if a!="0":M[idx[a],idx[a]]+=g
        if b!="0":M[idx[b],idx[b]]+=g
        if a!="0"and b!="0":M[idx[a],idx[b]]-=g;M[idx[b],idx[a]]-=g
    def current(n,a,b,g):
        if n=="0":return
        if a!="0":M[idx[n],idx[a]]+=g
        if b!="0":M[idx[n],idx[b]]-=g
    def q(bn,cn,vb,vc):
        gf=IS*math.exp((vb-e)/VT)/VT;gr=IS*math.exp((vb-vc)/VT)/VT
        for node,ff,rr in ((bn,1/BF,1/BR),(cn,1,-1-1/BR),("em",-1-1/BF,1)):
            current(node,bn,"em",ff*gf);current(node,bn,cn,rr*gr)
    linear("base","0",1/470+1/100000);Y[idx["base"],2]=1/100000
    linear("em","0",1/22000);linear("ca","0",1/(10000+2000*f));linear("cb","0",1/(12000-2000*f))
    q("base","ca",b,ca);q("0","cb",0.,cb)
    for j,(p,n)in enumerate((("ca","coupleda"),("cb","coupledb"))):
        k=9+j;M[idx[p],k]=1;M[idx[n],k]=-1;M[k,idx[p]]=1;M[k,idx[n]]=-1;Y[k,j]=1
    linear("coupleda","minus",1/10000);linear("coupledb","plus",1/10000)
    linear("plus","0",1/100000);linear("minus","out",1/100000)
    M[idx["out"],:]=0;M[idx["out"],idx["out"]]=1/A;M[idx["out"],idx["plus"]]=-1;M[idx["out"],idx["minus"]]=1
    sol=np.linalg.solve(M,Y);F=sol[9:,:]/1e-5
    return F[:,:2],F[:,2],sol[:9],np.array([b,e,ca,cb,0.,0.,0.,0.,0.])
def reference(p,x):
    F,G,H,dc=coefficients(p);M=np.zeros((4,4));M[:2,:2]=F;M[:2,2]=G;M[2,3]=1
    U=expm(M/RATE);s=np.zeros(2);out=[]
    for j,v in enumerate(x):
        if j:s=U[:2,:2]@s+U[:2,2]*x[j-1]+U[:2,3]*(v-x[j-1])*RATE
        out.append(H@np.r_[s,v]+dc)
    return np.asarray(out)
def measure():
    rows=[]
    for p in PROFILES:
        for amp in AMPS:
            x=stimulus(amp);want=reference(p,x)
            _,_,a=diode_probes(deck(*p),x,RATE,PROBES,sweep=False)
            got=np.column_stack([a[n]for n in PROBES])
            err=float(np.max(abs(got-want)))
            rows.append({"profile":p,"input_amplitude_v":amp,"max_error_v":err,
                "max_output_error_v":float(np.max(abs(got[:,-1]-want[:,-1]))),
                "trace_sha256":sha256(got.astype("<f8").tobytes()).hexdigest(),"pass":err<=LIMIT})
    return {"scope":"BMC109_linearized_authored_pair_FOH_vs_nonlinear_static_SPICE",
        "rows":rows,"passes":sum(q["pass"]for q in rows),"limit_v":LIMIT,"rate_hz":RATE,"frames_per_case":FRAMES,
        "actual_transistor_charge_storage_and_amplifier_dynamics_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
