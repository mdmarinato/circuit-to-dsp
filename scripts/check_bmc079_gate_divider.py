"""Original two documented gate output divider configurations, forced post-diode."""
import argparse
import itertools
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts import check_len_lfo_analog_threshold as worker

PRIOR="140350c93f862b306550ab437f4b11f06c32b9d80dbad7c23cef023b1434ccf1"
CONFIGS=((12.,2700.),(15.,3300.))
LOADS=(None,100000.,10000.,1000.)
PROBES=("gate","i(vpost)")
LIMIT=1e-10


def reference(series,drive,load):
    shunt=2200 if load is None else 1/(1/2200+1/load)
    current=drive/(series+shunt)
    return [current*shunt,-current]


def deck(series,drive,load):
    lines=["Visible gate divider, imposed post-diode voltage",f"Vpost post 0 {drive:.17g}",
           f"Rseries post gate {series:.17g}","Rground gate 0 2200"]
    if load is not None:lines.append(f"Rload gate 0 {load:.17g}")
    return lines+[".op",".end"]


def run(lines):
    p=subprocess.run([sys.executable,"-m","scripts.check_bmc079_gate_divider","--worker"],input=json.dumps(lines),
                     text=True,capture_output=True,cwd=ROOT,check=True,timeout=30)
    return json.loads(p.stdout)["values"]


def measure():
    if sha256((ROOT/"database/source-revision-audits/bmc079-intake-748.json").read_bytes()).hexdigest()!=PRIOR:
        raise ValueError("Exact original source differs")
    rows=[]
    for (rail,series),load in itertools.product(CONFIGS,LOADS):
        for drive in (0.,5.,rail-1.,rail-.5,rail):
            want=reference(series,drive,load);actual=run(deck(series,drive,load))
            err=max(abs(a-b)for a,b in zip(want,actual))
            rows.append({"documented_rail_v":rail,"documented_series_ohm":series,
                         "forced_post_diode_v":drive,"load_ohm":load,"expected":want,
                         "actual":actual,"max_error":err,"pass":err<=LIMIT})
    wanted=reference(3300.,15.,None)
    mutant=abs(run(deck(2700.,15.,None))[0]-wanted[0])
    if mutant<=LIMIT:raise ValueError("Incorrect 12V divider reused in 15V variant")
    return {"scope":"BMC079_documented_gate_divider_variants_forced_post_diode",
            "prior_receipt_sha256":PRIOR,"probes":PROBES,"limit":LIMIT,"rows":rows,
            "passes":sum(r["pass"]for r in rows),"nominal_unloaded_forced_output_v":{
                str(int(rail)):reference(series,rail,None)[0]for rail,series in CONFIGS},
            "wrong_12v_divider_in_15v_variant_error_v":mutant,
            "actual_comparator_diode_and_LED_loading_qualified":False,
            "exact_5v_gate_qualified":False,"whole_circuit_DSP_qualified":False,
            "physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--worker",action="store_true")
    if p.parse_args().worker:
        worker.PROBES=PROBES;print(json.dumps(worker.worker(json.load(sys.stdin)),allow_nan=False))
    else:print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
