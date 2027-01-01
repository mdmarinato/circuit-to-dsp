"""Authored static NPN Jacobian with original collector AC coupling."""
import itertools
import json
import math
import sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc109_generic_pair_dc import IS,BF,BR,VT,reference as dc_reference
from scripts.check_bmc109_differential_ac import A
from scripts.spice_decks import ac_responses
FREQS=(1.,20.,100.,1000.,10000.,20000.)
PROFILES=tuple(itertools.product((12.,15.),(-2.,-5.),(0.,.5,1.)))
PROBES=("base","em","ca","cb","coupleda","coupledb","plus","minus","out")
LIMIT=2e-4
def reference(rail,ctrl,f,hz):
    b,e,ca,cb=dc_reference(rail,ctrl,f,0)
    names=PROBES;idx={n:i for i,n in enumerate(names)}
    M=np.zeros((9,9),complex);y=np.zeros(9,complex)
    def linear(a,b,g):
        if a!="0":M[idx[a],idx[a]]+=g
        if b!="0":M[idx[b],idx[b]]+=g
        if a!="0"and b!="0":M[idx[a],idx[b]]-=g;M[idx[b],idx[a]]-=g
    def current(n,a,b,g):
        if n=="0":return
        if a!="0":M[idx[n],idx[a]]+=g
        if b!="0":M[idx[n],idx[b]]-=g
    def bjt(bn,cn,vb,vc):
        gf=IS*math.exp((vb-e)/VT)/VT;gr=IS*math.exp((vb-vc)/VT)/VT
        for node,ff,rr in ((bn,1/BF,1/BR),(cn,1,-1-1/BR),("em",-1-1/BF,1)):
            current(node,bn,"em",ff*gf);current(node,bn,cn,rr*gr)
    linear("base","0",1/470+1/100000);y[idx["base"]]=1/100000
    linear("em","0",1/22000);linear("ca","0",1/(10000+2000*f));linear("cb","0",1/(12000-2000*f))
    bjt("base","ca",b,ca);bjt("0","cb",0.,cb)
    cap=2j*math.pi*hz*1e-5
    linear("ca","coupleda",cap);linear("cb","coupledb",cap)
    linear("coupleda","minus",1/10000);linear("coupledb","plus",1/10000)
    linear("plus","0",1/100000);linear("minus","out",1/100000)
    M[idx["out"],:]=0;M[idx["out"],idx["out"]]=1/A
    M[idx["out"],idx["plus"]]=-1;M[idx["out"],idx["minus"]]=1
    return np.linalg.solve(M,y)
def deck(r,c,f):
    lines=[".netlist",f"Vp vp 0 DC {r}",f"Vctrl ctrl 0 DC {c}","Rinput in base 100k","Rsh base 0 470",
        f"Ra vp ca {10000+2000*f}",f"Rb vp cb {12000-2000*f}","Rtail em ctrl 22k",
        "Qa ca base em authored","Qb cb 0 em authored",f".model authored NPN(IS={IS} BF={BF} BR={BR} NF=1 NR=1)",
        "Ca ca coupleda 10u","Cb cb coupledb 10u","Rminus coupleda minus 10k","Rplusf coupledb plus 10k",
        "Rplus plus 0 100k","Rfb out minus 100k","Gamp 0 internal plus minus 1",f"Ramp internal 0 {A}","Eout out 0 internal 0 1",
        ".temp 27",".options tnom=27 gmin=1e-14 reltol=1e-10 abstol=1e-15 vntol=1e-12"]
    return "\n".join(lines+[".end",""])
def measure():
    raw=ac_responses({str(i):deck(*p)for i,p in enumerate(PROFILES)},FREQS,probes=PROBES)
    rows=[]
    for i,p in enumerate(PROFILES):
        for f,g in zip(FREQS,raw[str(i)]):
            w=reference(*p,f);err=max(abs(a-b)for a,b in zip(g,w))
            rows.append({"profile":p,"frequency_hz":f,"actual":[[x.real,x.imag]for x in g],"expected":[[x.real,x.imag]for x in w],
                "error_v_per_v":float(err),"numeric_pass":bool(err<=LIMIT)})
    return {"scope":"BMC109_authored_static_pair_small_signal_Jacobian_no_fitted_dynamic_model",
        "rows":rows,"passes":sum(q["numeric_pass"]for q in rows),"limit_v_per_v":LIMIT,"probes":PROBES,
        "actual_transistor_capacitances_and_TL074_bandwidth_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
