"""Visually reviewed SCANNER root CV network, conditional translated TL072 DC."""
import argparse,itertools,json,subprocess,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_super_scanner_visual_ledger import measure as ledger
from scripts.check_len_adder_signal_reference import model_bytes,TL072_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts import check_len_lfo_analog_threshold as worker
PROBES=("cvw","offsetw","ampA","scan_in")
FRACTIONS=(0.,.5,1.)
LIMIT=.01
BOUND=8.

def resistance(name,l,r,value):
    return f"R{name} {l} {r} {value:.17g}" if value else f"Vshort{name} {l} {r} 0"

def deck(model,v1,v3,f1,f5,wrong=False):
    return ["Conditional root SCANNER CV control",f"Vcv1 cv1 0 {v1}",f"Vcv3 cv3 0 {v3}","Vref ref 0 5",
            "R2 cv1 cvw 86.6k","R4 cv3 minusA 86.6k",
            resistance("1top","minusB" if not wrong else "0","cvw",100000*(1-f1)),resistance("1bottom","cvw","minusA",100000*f1),
            resistance("5top","ref","offsetw",100000*(1-f5)),resistance("5bottom","offsetw","0",100000*f5),
            "R6 offsetw minusA 86.6k","R7 ampA minusA 100k","R8 ampA minusB 100k","R9 scan_in minusB 100k",
            "Vplus vp 0 12","Vminus vn 0 -12","Xone 0 minusA vp vn ampA TL072","Xtwo 0 minusB vp vn scan_in TL072","Rload scan_in 0 100k",
            *model.strip().splitlines(),".op",".end"]

def reference(v1,v3,f1,f5):
    r1=100000*f1*(1-f1);r5=100000*f5*(1-f5)
    i1=v1/(86600+r1);i5=5*f5/(86600+r5)
    va=-100000*((1-f1)*i1+v3/86600+i5)
    vb=-va-100000*f1*i1
    return (i1*r1,i5*86600,va,vb)

def run(lines):
    p=subprocess.run([sys.executable,"-m","scripts.check_super_scanner_cv_dc","--worker"],input=json.dumps(lines),text=True,capture_output=True,cwd=ROOT,check=True,timeout=30)
    return json.loads(p.stdout)

def measure(directory,tl072):
    ledger(directory);model=translate_linear_poly(model_bytes(tl072,TL072_SHA));rows=[]
    for c in itertools.product((-5.,0.,5.),(-3.,0.,3.),FRACTIONS,FRACTIONS):
        result=run(deck(model,*c));want=reference(*c);err=float(max(abs(np.asarray(result["values"])-want)));guard=max(abs(want[2]),abs(want[3]))>BOUND
        rows.append({"forced_CV1_CV3_V":c[:2],"electrical_R1_R5_fractions":c[2:],"actual_V":result["values"],"independent_V":want,
                     "max_error_V":err,"ideal_linear_interval_exceeded":guard,"pass":not guard and err<=LIMIT})
    c=(3.,0.,1.,0.)
    wrong=run(deck(model,*c,wrong=True));neg=float(max(abs(np.asarray(wrong["values"])-reference(*c))))
    if neg<=LIMIT:raise ValueError("Wrong grounded R1 endpoint escaped")
    return {"scope":"conditional_original_root_CV_network_translated_TL072_family_DC","model_sha256":TL072_SHA,"limit_V":LIMIT,
            "linear_bound_V":BOUND,"probes":PROBES,"cases":len(rows),"passes":sum(x["pass"]for x in rows),"rows":rows,"wrong_grounded_R1_error_V":neg,
            "actual_TL072CD_grade_and_installed_device_qualified":False,"actual_pot_angle_and_5V_reference_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path);p.add_argument("--tl072",type=Path);p.add_argument("--worker",action="store_true");a=p.parse_args()
    if a.worker:worker.PROBES=PROBES;print(json.dumps(worker.worker(json.load(sys.stdin)),allow_nan=False))
    elif a.directory and a.tl072:print(json.dumps(measure(a.directory,a.tl072),sort_keys=True,separators=(",",":"),allow_nan=False))
    else:p.error("Require exact directory and TL072 model")
