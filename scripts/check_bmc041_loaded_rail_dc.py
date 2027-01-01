"""DC rail loading and externally supplied vs internally forced spread bias."""
import itertools
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_bmc041_four_outputs import deck as base_deck,reference,PROBES,LOAD_CASES,A
from scripts import check_len_lfo_analog_threshold as worker
PRIOR="627116467404d11328e689adf195b85520fdf27004e425703ddb5403b4b7d40d"
FRACTIONS=((0.,0.),(.1,.5),(.25,.25),(.5,.75),(1.,1.))
DRIVES=((-1.,.6),(.2,-.9),(.83,.71))
RAIL_LOADS=(1000.,10000.)
LIMIT=1e-7
NODES=("rail","vn",*PROBES)

def oracle(rail,f,drive,rail_load):
    rs,loads=LOAD_CASES[1];fs=f[0]
    k,_=reference(1.,f,(0.,0.),rs,loads)
    offset,_=reference(0.,f,drive,rs,loads)
    if fs<1:
        rt=100000*(1-fs);g=(1-k[0])/rt;i=-offset[0]/rt
    else:
        g=(2+k[2]/A)/100000;i=offset[2]/A/100000
    vp=(rail-10*i)/(1+10/rail_load+10*g);vn=-rail/(1+10/rail_load)
    signal,stages=reference(vp,f,drive,rs,loads)
    return [vp,vn,*signal],stages

def deck(rail,f,drive,rail_load,mutant=False):
    rs,loads=LOAD_CASES[1]
    b=base_deck(rail,f,drive,rs,loads)
    return [b[0],f"Vextp ep 0 DC {rail}",f"Vextn en 0 DC {-rail}",
            "Rfeedp ep rail "+("0.01"if mutant else "10"),"Rfeedn en vn 10",
            f"Rloadp rail 0 {rail_load}",f"Rloadn vn 0 {rail_load}",
            *[f"Cbulk{s} {n} 0 10u"for s,n in (("p","rail"),("n","vn"))],
            *[f"Cbypass{s}{i} {n} 0 10n"for s,n in (("p","rail"),("n","vn"))for i in range(3)],
            *b[2:]]

def run(lines):
    r=subprocess.run([sys.executable,"-m","scripts.check_bmc041_loaded_rail_dc","--worker"],input=json.dumps(lines),text=True,capture_output=True,cwd=ROOT,check=True,timeout=30)
    return json.loads(r.stdout)["values"]

def measure():
    raw=(ROOT/"database/source-revision-audits/bmc041-rail-spread-795.json").read_bytes()
    if sha256(raw).hexdigest()!=PRIOR:raise ValueError("Prior source rail diagnostic differs")
    rows=[]
    for rail,f,drive,rl in itertools.product((12.,15.),FRACTIONS,DRIVES,RAIL_LOADS):
        want,stages=oracle(rail,f,drive,rl)
        row={"external_rail_v":rail,"electrical_fractions":f,"forced_main_cv_v":drive,"imposed_rail_load_each_ohm":rl,
             "internal_rail_v":want[:2],"maximum_ideal_internal_v":max(stages),"minimum_ideal_internal_v":min(stages)}
        if max(stages)>=want[0]or min(stages)<=want[1]:
            row["status"]="refused_necessary_internal_rail_bound"
        else:
            got=run(deck(rail,f,drive,rl));err=max(abs(a-b)for a,b in zip(got,want))
            fixed,_=reference(rail,f,drive,*LOAD_CASES[1])
            row.update(status="conditional_finite_ideal_loaded_supply",actual=got,expected=want,
                       max_error_v=err,pass_all=err<=LIMIT,forced_internal_rail_output_delta_v=max(abs(a-b)for a,b in zip(fixed[-4:],want[-4:])))
        rows.append(row)
    want,_=oracle(12.,FRACTIONS[2],DRIVES[0],RAIL_LOADS[0]);bad=run(deck(12.,FRACTIONS[2],DRIVES[0],RAIL_LOADS[0],True))
    err=max(abs(a-b)for a,b in zip(want,bad))
    if err<=LIMIT:raise ValueError("Feed resistor mutation escaped")
    tested=[r for r in rows if "pass_all"in r]
    return {"scope":"BMC041_actual_DC_loaded_external_supply_to_internal_ideal_spread_paths",
            "prior_receipt_sha256":PRIOR,"probes":NODES,"limit_v":LIMIT,"rows":rows,"tested":len(tested),
            "passes":sum(r["pass_all"]for r in tested),"necessary_rail_refusals":len(rows)-len(tested),
            "near_short_positive_feed_mutant_error_v":err,"prior_refusals_retained":True,
            "actual_TL07xx_current_and_headroom_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    if "--worker"in sys.argv:
        worker.PROBES=NODES;print(json.dumps(worker.worker(json.load(sys.stdin)),allow_nan=False))
    else:print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
