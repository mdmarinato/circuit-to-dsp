"""Exact finite-ideal affine envelope for a rectangular two-input domain."""
import itertools
import json
import sys
from fractions import Fraction as Q
from hashlib import sha256
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc041_four_outputs import RAILS,FRACTIONS,LOAD_CASES,reference,PROBES

PRIOR="6d349ede6755b009b09f5c7cb3c86f0b8a1c9635620c49b45608bb11cacfd5ff"
AMP=Q(1)
R=Q(100000)
A=Q(100000000)
INTERNAL=("suminv","s1","s2","mainbuf","plus1","plus2","minus1","minus2","pinter1","pinter2")

def affine(rail,f,rs,loads):
    """Return exact coefficients in order (constant, main, CV)."""
    rail,fs,fc,rs=map(lambda v:Q(str(v)), (rail,*f,rs))
    zs=R*(1+fs*(1-fs));zc=R*(1+fc*(1-fc))
    # Each entry variable is an affine triple. Independent exact rational solves.
    den=1/zs+1/zc+(1+A)/R
    z=(rail*fs/zs/den,Q(0),fc/zc/den)
    mul=lambda x,k:tuple(v*k for v in x)
    add=lambda x,y:tuple(a+b for a,b in zip(x,y))
    w1=add((rail*fs*R/zs,0,0),mul(z,(zs-R)/zs))
    w2=add((0,0,fc*R/zc),mul(z,(zc-R)/zc))
    first=mul(z,-A);s1=mul(first,-A/(A+2));s2=mul(s1,2*A/(A+2))
    main=(Q(0),A/(1+A)*R/(R+rs),Q(0))
    piv=[mul(add(main,s),-A/(A+3))for s in (s1,s2)]
    pp=[mul(x,-A/(A+2))for x in piv]
    mm=[mul(add(main,mul(s,-1)),A/(A+2))for s in (s1,s2)]
    raw=pp+mm
    return [w1,w2,first,s1,s2,main,*raw,*[mul(x,Q(str(l))/(1000+Q(str(l))))for x,l in zip(raw,loads)]],[first,s1,s2,main,*raw,*piv]

def eval_at(coeff,main,cv):
    return coeff[0]+coeff[1]*main+coeff[2]*cv

def bounds(coeff,amp=AMP):
    return abs(coeff[0])+amp*(abs(coeff[1])+abs(coeff[2]))

def measure():
    raw=(ROOT/"database/source-revision-audits/bmc041-four-outputs-786.json").read_bytes()
    if sha256(raw).hexdigest()!=PRIOR:raise ValueError("Prior finite ideal receipt differs")
    prior=json.loads(raw)
    rows=[]
    for rail,f,(rs,loads) in itertools.product(RAILS,FRACTIONS,LOAD_CASES):
        out,internal=affine(rail,f,rs,loads)
        peaks=[bounds(x)for x in internal]
        corners=[max(abs(eval_at(x,m,c))for m,c in itertools.product((-AMP,AMP),repeat=2))for x in internal]
        if peaks!=corners:raise ValueError("Affine corner theorem disagrees")
        errs=[];grid=0
        for main,cv in itertools.product((-1,-.5,0,.5,1),repeat=2):
            expect,stage=reference(rail,f,(main,cv),rs,loads)
            got=[float(eval_at(x,Q(str(main)),Q(str(cv))))for x in out]
            errs.append(max(abs(a-b)for a,b in zip(got,expect)))
            if any(abs(v)>float(p)+1e-12 for v,p in zip(stage,peaks)):raise ValueError("Interior escapes envelope")
            grid+=1
        peak=max(peaks)
        rows.append({"rail_v":rail,"electrical_fractions":f,"main_source_ohm":rs,"receiver_loads_ohm":loads,
                     "output_coefficients":[[str(v)for v in x]for x in out],"internal_max_abs_v":[str(v)for v in peaks],
                     "strictly_inside_ideal_rails_for_entire_box":peak<Q(str(rail)),
                     "grid_points":grid,"max_grid_oracle_error_v":max(errs)})
    return {"scope":"BMC041_exact_finite_ideal_affine_two_input_box_necessary_rail_boundary",
            "prior_receipt_sha256":PRIOR,"prior_rail_refusals_retained":prior["rail_refusals"],
            "prior_numeric_refusals_retained":prior["tested"]-prior["passes"],
            "input_abs_bound_v":str(AMP),"output_probes":PROBES,"internal_probes":INTERNAL,"rows":rows,
            "boxes_inside_ideal_rails":sum(r["strictly_inside_ideal_rails_for_entire_box"]for r in rows),
            "grid_points_total":sum(r["grid_points"]for r in rows),"actual_headroom_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
