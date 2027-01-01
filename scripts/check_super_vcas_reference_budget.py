"""Original conflicting R1 alternatives: conditional forced voltage, not CJ431 model."""
import argparse,itertools,json,subprocess,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_super_vcas_visual_boundary import measure as visual
from scripts import check_len_lfo_analog_threshold as worker

RAILS=(4.9,5.1,10.,12.,13.)
REFS=(4.8,5.,5.2)
BIASES=(0.,1e-6,5e-6)
R1S=(1000,2000)
PROBES=("reference","tap","i(vrail)","i(vforced)")
LIMIT=1e-10

def deck(rail,ref,bias,r1,*,wrong=False):
    return ["VCAs forced positive reference branch",
            f"Vrail rail 0 {rail}",f"Vforced reference 0 {ref}",
            f"R1 rail reference {r1}","R4 reference tap 10k",
            "R5 tap 0 "+("20k" if wrong else "10k"),
            f"Isensitivity tap 0 {bias}",".op",".end"]

def reference(rail,ref,bias,r1):
    tap=ref/2-bias*5000
    feed=(rail-ref)/r1
    return [ref,tap,-feed,feed-(ref-tap)/10000]

def run(lines):
    p=subprocess.run([sys.executable,"-m","scripts.check_super_vcas_reference_budget","--worker"],
        input=json.dumps(lines),text=True,capture_output=True,cwd=ROOT,check=True,timeout=30)
    return json.loads(p.stdout)

def measure(directory,datasheet):
    v=visual(directory,datasheet)
    if (v["root_R1_PDF_ohm"],v["root_R1_BOM_ohm"])!=(2000,1000) or v["R1_installed_value"] is not None:
        raise ValueError("Original R1 alternatives not preserved")
    rows=[]
    for r1,rail,ref,bias in itertools.product(R1S,RAILS,REFS,BIASES):
        wanted=reference(rail,ref,bias,r1);o=run(deck(rail,ref,bias,r1))
        err=float(max(abs(np.asarray(o["values"])-wanted)))
        rows.append({"R1_ohm":r1,"R1_source":"BOM" if r1==1000 else "PDF",
                    "forced_post_protection_rail_V":rail,"forced_reference_V":ref,
                    "hypothetical_reference_pin_sink_A":bias,"actual":o["values"],"independent":wanted,
                    "max_error":err,"numeric_pass":err<=LIMIT,
                    "positive_residual_shunt_sink_current":wanted[3]>0})
    wrong=run(deck(12,5,0,2000,wrong=True))
    neg=float(max(abs(np.asarray(wrong["values"])-reference(12,5,0,2000))))
    if neg<=LIMIT:raise ValueError("Wrong divider ratio escaped")
    return {"scope":"VCAs_original_R1_alternatives_forced_positive_reference_current_budget",
            "probes":PROBES,"limit":LIMIT,"cases":len(rows),
            "numeric_passes":sum(r["numeric_pass"]for r in rows),
            "positive_residual_current_cases":sum(r["positive_residual_shunt_sink_current"]for r in rows),
            "positive_residual_by_R1":{str(r1):sum(r["positive_residual_shunt_sink_current"]for r in rows if r["R1_ohm"]==r1)for r1 in R1S},
            "rows":rows,"wrong_R5_error":neg,"installed_R1_ohm":None,
            "CJ431_reference_pin_current_and_regulation_qualified":False,
            "TL072_buffer_and_negative_reference_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path);p.add_argument("--datasheet",type=Path);p.add_argument("--worker",action="store_true");a=p.parse_args()
    if a.worker:worker.PROBES=PROBES;print(json.dumps(worker.worker(json.load(sys.stdin)),allow_nan=False))
    elif a.directory and a.datasheet:print(json.dumps(measure(a.directory,a.datasheet),sort_keys=True,separators=(",",":"),allow_nan=False))
    else:p.error("Require exact source and manufacturer pin table")
