"""Conditional ideal jack-return routing and polarity constrained recombination."""
import argparse
import itertools
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts import check_len_lfo_analog_threshold as worker

PRIOR="a15241b00abd692311fbf3a900cc2525a737b32d3dd14e0f29f611255bd91641"
TOTALS=(-5.,-1.,0.,1.,5.)
MASKS=tuple(itertools.product((False,True),repeat=2))
RETURNS=((.8,-.7),(-.8,.7),(0.,0.))
LOADS=(10000.,100000.)
RS=1000.
A=1e6
PROBES=("jackp","jackn","retp","retn","rectp","rectn","mix","out")
LIMIT=3e-5


def reference(total,mask,external,load):
    first=(max(total,0.),min(total,0.))
    jack=[]
    for value,patched in zip(first,mask):
        effective=load if patched else 1/(1/load+1/100000)
        jack.append(value*effective/(1000+effective))
    ret=[v*100000/(RS+100000) if patched else j
         for v,patched,j in zip(external,mask,jack)]
    rect=(-max(ret[0],0.),-min(ret[1],0.))
    mix=-sum(rect)
    return jack+ret+list(rect)+[mix,mix*load/(1000+load)]


def deck(total,mask,external,load,*,mutant=None):
    lines=["Conditional ideal original routing, explicit zero mathematical boundary",
           f"Vfirstp firstp 0 {max(total,0.):.17g}",
           f"Vfirstn firstn 0 {min(total,0.):.17g}"]
    for index,suffix in enumerate(("p","n")):
        lines += [f"Rseries{suffix} first{suffix} jack{suffix} 1k",
                  f"Rload{suffix} jack{suffix} 0 {load:.17g}",
                  f"Rreturn{suffix} ret{suffix} 0 100k"]
        if mask[index] and mutant!="always_normal":
            lines += [f"Vexternal{suffix} external{suffix} 0 {external[index]:.17g}",
                      f"Rsource{suffix} external{suffix} ret{suffix} {RS:.17g}"]
        else:
            target=("n"if suffix=="p"else"p")if mutant=="swapped_normals"else suffix
            lines.append(f"Vnormal{suffix} ret{suffix} jack{target} 0")
    if mutant=="no_polarity_filter":
        lines += ["Erectp rectp 0 retp 0 -1","Erectn rectn 0 retn 0 -1"]
    else:
        lines += ["Brectp rectp 0 V=-max(V(retp),0)","Brectn rectn 0 V=-min(V(retn),0)"]
    lines += ["Rmixp rectp minus 100k","Rmixn rectn minus 100k","Rmixfb mix minus 100k",
              f"Emix mix 0 0 minus {A:.17g}","Rout mix out 1k",f"Rloadout out 0 {load:.17g}"]
    return lines+[".op",".end"]


def run(lines):
    p=subprocess.run([sys.executable,"-m","scripts.check_bmc097_recombiner_ideal","--worker"],
                     input=json.dumps(lines),text=True,capture_output=True,cwd=ROOT,check=True,timeout=30)
    return json.loads(p.stdout)["values"]


def measure():
    raw=(ROOT/"database/source-revision-audits/bmc097-forced-rectifier-725.json").read_bytes()
    if sha256(raw).hexdigest()!=PRIOR:raise ValueError("Prior forced branch receipt differs")
    rows=[]
    for total,mask,external,load in itertools.product(TOTALS,MASKS,RETURNS,LOADS):
        want=reference(total,mask,external,load);a=run(deck(total,mask,external,load))
        err=max(abs(x-y)for x,y in zip(a,want))
        rows.append({"forced_pre_split_total_v":total,"patched_return_mask":mask,"external_return_v":external,
                     "load_ohm":load,"expected":want,"actual":a,"max_error_v":err,"pass":err<=LIMIT})
    mutants={}
    for mutant,total,mask,external in (("swapped_normals",1.,(False,False),RETURNS[0]),
                                       ("always_normal",1.,(True,True),RETURNS[0]),
                                       ("no_polarity_filter",1.,(True,True),RETURNS[1])):
        actual=run(deck(total,mask,external,10000.,mutant=mutant))
        err=abs(actual[-1]-reference(total,mask,external,10000.)[-1])
        if err<=LIMIT:raise ValueError(mutant+" escaped")
        mutants[mutant]=err
    return {"scope":"BMC097_visible_normal_routing_conditional_ideal_polarity_recombiner",
            "prior_receipt_sha256":PRIOR,"probes":PROBES,"voltage_limit_v":LIMIT,
            "rows":rows,"passes":sum(r["pass"]for r in rows),
            "mutant_output_errors_v":mutants,"mathematical_zero_only":True,
            "actual_diode_zero_branch_refusals_retained":16,
            "physical_jacks_and_board_polarity_qualified":False,
            "actual_diode_and_opamp_qualified":False,"whole_circuit_DSP_qualified":False,
            "physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--worker",action="store_true")
    if p.parse_args().worker:
        worker.PROBES=PROBES;print(json.dumps(worker.worker(json.load(sys.stdin)),allow_nan=False))
    else:print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
