"""Held-out generic sign-routing Vult versus actual independent PWL ngspice."""
import itertools
import json
import sys
from hashlib import sha256
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_ideal_rectifier_recombiner_runtime import render,RATE,LOAD,RS
from scripts.spice_decks import diode_probes

PRIOR="040b55227b5e0a719a93d1fa0dfd960355eb0aa2bd8506519571cf6bf90aa08c"
FRAMES=4800
MASKS=tuple(itertools.product((0,1),repeat=2))
PROBES=("total","jackp","jackn","retp","retn","rectp","rectn","mix","out")
LIMIT=5e-6


def frames(mask):
    t=np.arange(FRAMES)/RATE
    rng=np.random.default_rng(733)
    x=np.column_stack([.024*np.sin(2*np.pi*83*t)+.007*np.where(np.arange(FRAMES)<1700,1,-1),
                       .021*np.cos(2*np.pi*119*t),.037*np.sin(2*np.pi*741*t)+.008*rng.choice((-1.,1.),size=FRAMES),
                       .041*np.sin(2*np.pi*251*t),.031*np.cos(2*np.pi*197*t),
                       np.full(FRAMES,mask[0]),np.full(FRAMES,mask[1])])
    x[0]=0.
    return x


def pwl(name,node,values):
    return [f"V{name} {node} 0 DC 0 PWL(",*(f"+ {i/RATE:.16g} {v:.16g}"for i,v in enumerate(values)),"+ )"]


def deck(x,mask):
    lines=[".netlist"]
    for name,col in (("dc1",0),("dc2",1),("extp",3),("extn",4)):
        lines+=pwl(name,name,x[:,col])
    lines += ["Rsource1 dc1 d1 1k","Rsource2 dc2 d2 1k","Rsourceac in acjack 1k",
              "Cac acjack acnode .1u","Rin1 d1 minus 100k","Rin2 d2 minus 100k","Rinac acnode minus 100k",
              "Rfb sum minus 100k","Esum sum 0 0 minus 1e9",
              "Etotal total 0 sum 0 -1","Bfirstp firstp 0 V=max(V(total),0)",
              "Bfirstn firstn 0 V=min(V(total),0)"]
    for suffix,patched in zip(("p","n"),mask):
        lines += [f"Rseries{suffix} first{suffix} jack{suffix} 1k",
                  f"Rload{suffix} jack{suffix} 0 {LOAD:g}",f"Rreturn{suffix} ret{suffix} 0 100k"]
        if patched:lines.append(f"Rsource{suffix} ext{suffix} ret{suffix} {RS:g}")
        else:lines.append(f"Vnormal{suffix} ret{suffix} jack{suffix} 0")
    lines += ["Brectp rectp 0 V=-max(V(retp),0)","Brectn rectn 0 V=-min(V(retn),0)",
              "Rmixp rectp mixminus 100k","Rmixn rectn mixminus 100k","Rmixfb mix mixminus 100k",
              "Emix mix 0 0 mixminus 1e9","Rout mix out 1k",f"Rloadout out 0 {LOAD:g}",".end",""]
    return "\n".join(lines)


def measure():
    if sha256((ROOT/"database/source-revision-audits/ideal-rectifier-recombiner-runtime-727.json").read_bytes()).hexdigest()!=PRIOR:
        raise ValueError("Exact prior compiled receipt differs")
    rows=[]
    for mask in MASKS:
        x=frames(mask)
        _,_,obs=diode_probes(deck(x,mask),x[:,2],RATE,PROBES,sweep=False)
        want=np.column_stack([obs[k]for k in PROBES])
        j,c=render(x)
        ej=float(np.max(abs(j-want)));ec=float(np.max(abs(c-want)))
        rows.append({"fixed_return_mask":mask,"trace_sha256":sha256(want.astype("<f8").tobytes()).hexdigest(),
                     "JS_max_error_v":ej,"native_max_error_v":ec,"pass":ej<=LIMIT and ec<=LIMIT})
    return {"scope":"original_generic_ideal_rectifier_recombiner_independent_PWL_holdout",
            "prior_receipt_sha256":PRIOR,"sample_rate_hz":RATE,"frames_per_case":FRAMES,
            "limit_v":LIMIT,"rows":rows,"passes":sum(r["pass"]for r in rows),
            "scalar_comparisons_per_host":len(rows)*FRAMES*len(PROBES),
            "actual_diode_switching_and_hardware_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
