"""Loaded cutoff potentiometers and input sum at the isolated source PNP base boundary."""
import argparse
import itertools
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_super_vcas_slider_cv import segment
from scripts import check_len_lfo_analog_threshold as worker

PRIOR="eacc80c624d06c63cdc3652579d7ebcca868925e9df9b66cf7a8073485ee3ec1"
FRACTIONS=((0.,0.,0.),(1.,1.,1.),(.5,.5,.5),(.25,.75,.1),(.9,.2,.8),(.1,.9,.25))
CVS=((-5.,-5.),(5.,5.),(-2.,3.),(3.,-2.),(0.,0.))
CURRENTS=(-100e-6,0.,100e-6)
PROBES=("cutoff","ccv","trim","mix")
LIMIT=1e-9


def reference(fractions,cvs,current):
    pots=[(12.,-12.,fractions[0],100000.),(cvs[0],0.,fractions[1],47000.),
          (12.,-12.,fractions[2],100000.)]
    branches=[]
    for top,bottom,f,r in pots:
        v=bottom+(top-bottom)*f
        thev=100000*f*(1-f)
        branches.append((v,thev,r))
    # Ibase is a signed imposed current into the source node, not modeled BJT current.
    rhs=sum(v/(thev+r)for v,thev,r in branches)+cvs[1]/100000-12/150000+current
    g=sum(1/(thev+r)for _,thev,r in branches)+1/100000+1/150000+1/1000
    mix=rhs/g
    return [v+(mix-v)*thev/(r+thev)for v,thev,r in branches]+[mix]


def deck(fractions,cvs,current,*,mutant=False):
    lines=["Original BMC080 isolated cutoff mix", "Vplus vp 0 12","Vminus vn 0 -12",
           f"Vcv1 cv1 0 {cvs[0]:.17g}",f"Vcv2 cv2 0 {cvs[1]:.17g}"]
    for name,top,bot,f,r in zip(("cutoff","ccv","trim"),("vp","cv1","vp"),("vn","0","vn"),
                                fractions,(100000,100000 if mutant else 47000,100000)):
        lines.extend([segment(name+"upper",top,name,100000*(1-f)),
                      segment(name+"lower",name,bot,100000*f),f"R{name} {name} mix {r}"])
    return lines+["Rcv2 cv2 mix 100k","Roffset vn mix 150k","Rground mix 0 1k",
                  f"Iimposed 0 mix {current:.17g}",".op",".end"]


def run(lines):
    p=subprocess.run([sys.executable,"-m","scripts.check_bmc080_cutoff_mix","--worker"],
                     input=json.dumps(lines),text=True,capture_output=True,cwd=ROOT,check=True,timeout=30)
    return json.loads(p.stdout)["values"]


def measure():
    if sha256((ROOT/"database/source-revision-audits/bmc080-intake-758.json").read_bytes()).hexdigest()!=PRIOR:
        raise ValueError("Exact source differs")
    rows=[]
    for f,cv,cur in itertools.product(FRACTIONS,CVS,CURRENTS):
        want=reference(f,cv,cur);actual=run(deck(f,cv,cur))
        err=max(abs(a-b)for a,b in zip(want,actual))
        rows.append({"electrical_fractions":f,"imposed_cv_v":cv,"imposed_base_injection_a":cur,
                     "expected":want,"actual":actual,"max_error_v":err,"pass":err<=LIMIT})
    f,cv,cur=(.5,.5,.5),(5.,5.),0.
    mutant=max(abs(a-b)for a,b in zip(run(deck(f,cv,cur,mutant=True)),reference(f,cv,cur)))
    if mutant<=LIMIT:raise ValueError("Incorrect 100k CCV mix escaped")
    return {"scope":"BMC080_original_cutoff_CCV_trim_and_CV2_loaded_passive_mix_forced_PNP_base_current",
            "source_sha256":PRIOR,"rail_v":12,"probes":PROBES,"limit_v":LIMIT,
            "rows":rows,"passes":sum(r["pass"]for r in rows),"wrong_CCV_resistor_error_v":mutant,
            "actual_BJT_base_current_and_ladder_bias_qualified":False,"actual_pot_taper_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--worker",action="store_true")
    if p.parse_args().worker:
        worker.PROBES=PROBES;print(json.dumps(worker.worker(json.load(sys.stdin)),allow_nan=False))
    else:print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
