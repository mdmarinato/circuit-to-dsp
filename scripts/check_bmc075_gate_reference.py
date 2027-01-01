"""Original gate threshold pot and explicit hypothetical comparator loading."""
import argparse
import itertools
import json
import sys
import subprocess
from hashlib import sha256
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_super_vcas_slider_cv import segment
from scripts import check_len_lfo_analog_threshold as worker

PRIOR="59e2e49763586b3e34cfdcef801b55bfcaa03c0298aef8cf992474368a3a2689"
RAILS=(11.4,12.,12.6)
FRACTIONS=(0.,.1,.25,.5,.75,1.)
LOADS=(None,1000000.,10000000.)
PROBES=("top","wiper","i(vrail)")
LIMIT=1e-10


def reference(rail,f,load):
    top=100000*(1-f);bottom=100000*f
    b=bottom if load is None or bottom==0 else 1/(1/bottom+1/load)
    cur=rail/(10000+top+b)
    return [rail-cur*10000,cur*b,-cur]


def deck(rail,f,load,*,mutant=False):
    lines=["Visible BMC075 gate comparator threshold pot",f"Vrail rail 0 {rail:.17g}",
           "Rfeed rail top "+("1"if mutant else"10k"),segment("potupper","top","wiper",100000*(1-f)),
           segment("potlower","wiper","0",100000*f)]
    if load is not None:lines.append(f"Rinput wiper 0 {load:.17g}")
    return lines+[".op",".end"]


def run(lines):
    p=subprocess.run([sys.executable,"-m","scripts.check_bmc075_gate_reference","--worker"],
                     input=json.dumps(lines),text=True,capture_output=True,cwd=ROOT,check=True,timeout=30)
    return json.loads(p.stdout)["values"]


def measure():
    if sha256((ROOT/"database/source-revision-audits/bmc075-intake-735.json").read_bytes()).hexdigest()!=PRIOR:
        raise ValueError("Exact source review differs")
    rows=[]
    for rail,f,load in itertools.product(RAILS,FRACTIONS,LOADS):
        wanted=reference(rail,f,load);actual=run(deck(rail,f,load))
        error=max(abs(a-b)for a,b in zip(actual,wanted))
        rows.append({"forced_rail_v":rail,"electrical_fraction":f,"hypothetical_comp_input_ohm":load,
                     "expected":wanted,"actual":actual,"max_error":error,"pass":error<=LIMIT})
    actual=run(deck(12.,1.,None,mutant=True))
    error=abs(actual[1]-reference(12.,1.,None)[1])
    if error<=LIMIT:raise ValueError("Missing 10k rail-feed mutant escaped")
    return {"scope":"BMC075_visible_gate_threshold_pot_conditional_DC",
            "prior_receipt_sha256":PRIOR,"limit":LIMIT,"probes":PROBES,
            "nominal_open_loaded_threshold_range_v":[reference(12.,0.,None)[1],reference(12.,1.,None)[1]],
            "rows":rows,"passes":sum(r["pass"]for r in rows),"missing_feed_mutant_error_v":error,
            "actual_gate_comparator_output_and_taper_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--worker",action="store_true")
    if p.parse_args().worker:
        worker.PROBES=PROBES;print(json.dumps(worker.worker(json.load(sys.stdin)),allow_nan=False))
    else:print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
