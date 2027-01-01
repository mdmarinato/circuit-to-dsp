"""Conditional passive comparator threshold ladders, no switch timing inference."""
import argparse
import itertools
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
from fractions import Fraction

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts import check_len_lfo_analog_threshold as worker

PRIOR="59e2e49763586b3e34cfdcef801b55bfcaa03c0298aef8cf992474368a3a2689"
RAILS=(11.4,12.,12.6)
LOADS=(None,1000000.,10000000.)
PROBES=("neghigh","neglow","positive")
LIMIT=1e-10


def reference(rail,high_load,low_load,pos_load):
    # Exact rational two-node MNA; convert only final values to binary64.
    # Avoid platform-dependent LAPACK last-bit differences in the oracle.
    q=lambda v:Fraction(str(v))
    g1,g2,g3=Fraction(1,470000),Fraction(1,10000),Fraction(1,1000)
    sh=[0 if v is None else 1/q(v) for v in (high_load,low_load,pos_load)]
    a=g1+g2+sh[0];b=g2+g3+sh[1]
    det=a*b-g2*g2
    rhs=-q(rail)*g1
    pos=(q(rail)/100000)/(Fraction(1,100000)+g3+sh[2])
    return list(map(float,(rhs*b/det,rhs*g2/det,pos)))


def deck(rail,high_load,low_load,pos_load,*,mutant=False):
    lines=["Original BMC075 passive thresholds",f"Vneg vn 0 {-rail:.17g}",f"Vpos vp 0 {rail:.17g}",
           "Rhigh vn neghigh 470k","Rmid neghigh neglow "+("100k"if mutant else"10k"),
           "Rlow neglow 0 1k","Rpos vp positive 100k","Rposlow positive 0 1k"]
    for node,load in zip(PROBES,(high_load,low_load,pos_load)):
        if load is not None:lines.append(f"Rload{node} {node} 0 {load:.17g}")
    return lines+[".op",".end"]


def run(lines):
    p=subprocess.run([sys.executable,"-m","scripts.check_bmc075_thresholds","--worker"],
                     input=json.dumps(lines),text=True,capture_output=True,cwd=ROOT,check=True,timeout=30)
    return json.loads(p.stdout)["values"]


def measure():
    if sha256((ROOT/"database/source-revision-audits/bmc075-intake-735.json").read_bytes()).hexdigest()!=PRIOR:
        raise ValueError("Exact source review differs")
    rows=[]
    for rail,high,low,pos in itertools.product(RAILS,LOADS,LOADS,LOADS):
        wanted=reference(rail,high,low,pos)
        actual=run(deck(rail,high,low,pos))
        err=max(abs(a-b)for a,b in zip(actual,wanted))
        rows.append({"forced_rail_magnitude_v":rail,"hypothetical_loads_ohm":[high,low,pos],
                     "expected":wanted,"actual":actual,"max_error_v":err,"pass":err<=LIMIT})
    wanted=reference(12.,None,None,None);actual=run(deck(12.,None,None,None,mutant=True))
    error=max(abs(a-b)for a,b in zip(actual,wanted))
    if error<=LIMIT:raise ValueError("Wrong negative ladder escaped")
    return {"scope":"BMC075_visible_passive_threshold_ladders_conditional_DC",
            "prior_receipt_sha256":PRIOR,"nominal_rail_v":12,
            "other_rails_hypothetical_only":True,"probes":PROBES,"limit_v":LIMIT,"rows":rows,
            "passes":sum(r["pass"]for r in rows),"nominal_no_load_v":wanted,
            "wrong_ladder_error_v":error,"actual_comparator_input_loading_qualified":False,
            "actual_CD4066_control_and_switch_timing_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--worker",action="store_true")
    if p.parse_args().worker:
        worker.PROBES=PROBES;print(json.dumps(worker.worker(json.load(sys.stdin)),allow_nan=False))
    else:print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
