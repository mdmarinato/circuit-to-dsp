"""Conditional nominal negative reference budget, exact original R/loads, no shunt model."""
import argparse,itertools,json,subprocess,sys
from hashlib import sha256
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_super_svfs_intake import pinned
from scripts import check_len_lfo_analog_threshold as worker
DOC_SHA="0a502243bdc01b8fe51f6952509226b5015b13fa2c61cc5a843a24318f489911"
RAILS=(-10.,-10.05,-10.5,-12.,-13.)
REFS=(9.9,10.,10.1)
FRACTIONS=((0.,0.),(.5,.5),(1.,1.),(0.,1.))
MIN=135e-6
MAX=.015
LIMIT=1e-10
PROBES=("ref","i(vref)","i(vrail)")

def segment(name,a,b,value):
    return f"R{name} {a} {b} {value:.17g}"if value else f"Vshort{name} {a} {b} 0"

def deck(rail,mag,fs,wrong=False):
    rows=["Conditional SVFs negative reference current budget",f"Vrail rail 0 {rail}",f"Vref 0 ref {mag}",f"Rfeed ref rail {'300'if wrong else '150'}"]
    for k,f in enumerate(fs):
        rows += [segment(f"top{k}","0",f"w{k}",100000*f),segment(f"bottom{k}",f"w{k}",f"b{k}",100000*(1-f)),
                 f"Rlow{k} b{k} ref 1k",f"Roffset{k} w{k} 0 75k"]
    return [*rows,".op",".end"]

def reference(rail,mag,fs):
    load=0.
    for f in fs:
        top=100000*f;bottom=100000*(1-f)+1000
        effective=0. if top==0 else 1/(1/top+1/75000)
        load+=mag/(bottom+effective)
    feed=(-mag-rail)/150
    return (-mag,feed-load,feed)

def run(lines):
    p=subprocess.run([sys.executable,"-m","scripts.check_super_svfs_negative_reference","--worker"],input=json.dumps(lines),text=True,capture_output=True,cwd=ROOT,check=True,timeout=30)
    return json.loads(p.stdout)

def measure(directory,doc):
    f=pinned(directory);bom=f["jlcpcb/SVFs_2164_2021_REV3_JLCBOM.csv"]
    if b"150\xce\xa9 0603,R1"not in bom or b"LM4040-10V,D2"not in bom:raise ValueError("Original reference BOM differs")
    if doc.is_symlink()or not doc.is_file()or sha256(doc.read_bytes()).hexdigest()!=DOC_SHA:raise ValueError("Archived TI reference document differs")
    rows=[]
    for rail,mag,fs in itertools.product(RAILS,REFS,FRACTIONS):
        want=reference(rail,mag,fs);o=run(deck(rail,mag,fs));err=float(max(abs(np.asarray(o["values"])-want)))
        guard=not MIN<=want[1]<=MAX
        rows.append({"forced_post_protection_negative_rail_V":rail,"forced_reference_magnitude_V":mag,"conditional_FREQ_electrical_fractions":fs,
                     "actual":o["values"],"independent":want,"max_error":err,"conditional_current_interval_exceeded":guard,
                     "numeric_pass":err<=LIMIT,"pass":err<=LIMIT and not guard})
    wrong=run(deck(-12,10,(.5,.5),True));neg=float(max(abs(np.asarray(wrong["values"])-reference(-12,10,(.5,.5)))))
    if neg<=LIMIT:raise ValueError("Wrong 150 ohm resistor escaped")
    return {"scope":"original_visible_SVFs_negative_reference_current_budget_using_forced_voltage",
            "TI_family_candidate_datasheet_sha256":DOC_SHA,"candidate_current_interval_A":[MIN,MAX],
            "candidate_minimum_full_industrial_range_D_grade_10V_A":MIN,"source_manufacturer_grade_unknown":True,
            "probes":PROBES,"limit":LIMIT,"cases":len(rows),"numeric_passes":sum(v["numeric_pass"]for v in rows),"passes":sum(v["pass"]for v in rows),
            "rows":rows,"wrong_R1_error_A":neg,"actual_LM4040_and_protection_diode_voltage_and_temperature_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path);p.add_argument("--datasheet",type=Path);p.add_argument("--worker",action="store_true");a=p.parse_args()
    if a.worker:worker.PROBES=PROBES;print(json.dumps(worker.worker(json.load(sys.stdin)),allow_nan=False))
    elif a.directory and a.datasheet:print(json.dumps(measure(a.directory,a.datasheet),sort_keys=True,separators=(",",":"),allow_nan=False))
    else:p.error("Require exact source and TI candidate document")
