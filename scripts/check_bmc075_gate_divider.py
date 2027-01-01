"""Forced post-diode gate voltage divider with explicit external loading."""
import argparse
import itertools
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts import check_len_lfo_analog_threshold as worker

PRIOR="59e2e49763586b3e34cfdcef801b55bfcaa03c0298aef8cf992474368a3a2689"
DRIVES=(0.,5.,8.,10.,11.5,12.)
LOADS=(None,100000.,10000.,1000.)
PROBES=("gate","i(vpost)")
LIMIT=1e-10


def reference(drive,load):
    sh=2200 if load is None else 1/(1/2200+1/load)
    current=drive/(2700+sh)
    return [current*sh,-current]


def deck(drive,load,*,mutant=False):
    lines=["BMC075 conditioned gate divider, no fitted diode/clamp",
           f"Vpost post 0 {drive:.17g}","Rseries post gate "+("2200"if mutant else"2700"),
           "Rground gate 0 2200"]
    if load is not None:lines.append(f"Rload gate 0 {load:.17g}")
    return lines+[".op",".end"]


def run(lines):
    p=subprocess.run([sys.executable,"-m","scripts.check_bmc075_gate_divider","--worker"],
                     input=json.dumps(lines),text=True,capture_output=True,cwd=ROOT,check=True,timeout=30)
    return json.loads(p.stdout)["values"]


def measure():
    if sha256((ROOT/"database/source-revision-audits/bmc075-intake-735.json").read_bytes()).hexdigest()!=PRIOR:
        raise ValueError("Exact source review differs")
    rows=[]
    for drive,load in itertools.product(DRIVES,LOADS):
        want=reference(drive,load);actual=run(deck(drive,load))
        err=max(abs(a-b)for a,b in zip(actual,want))
        rows.append({"forced_post_diode_v":drive,"hypothetical_external_load_ohm":load,
                     "expected":want,"actual":actual,"max_error":err,"pass":err<=LIMIT})
    want=reference(12.,None);wrong=run(deck(12.,None,mutant=True))
    error=abs(wrong[0]-want[0])
    if error<=LIMIT:raise ValueError("Wrong equal divider escaped")
    return {"scope":"BMC075_gate_post_diode_forced_divider_loading",
            "prior_receipt_sha256":PRIOR,"probes":PROBES,"limit":LIMIT,
            "rows":rows,"passes":sum(r["pass"]for r in rows),
            "nominal_12v_forced_post_diode_unloaded_output_v":want[0],
            "forced_post_diode_for_5v_open_load_v":5*(2700+2200)/2200,
            "wrong_equal_divider_error_v":error,
            "actual_output_diode_LED_and_comparator_qualified":False,"exact_5v_gate_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--worker",action="store_true")
    if p.parse_args().worker:
        worker.PROBES=PROBES;print(json.dumps(worker.worker(json.load(sys.stdin)),allow_nan=False))
    else:print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
