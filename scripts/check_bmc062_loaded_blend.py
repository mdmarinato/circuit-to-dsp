"""Source-faithful standard loaded blend analysis; no original drawing redistribution."""
import argparse,itertools,json,subprocess,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_bmc062_intake import measure as intake
from scripts.check_super_vcas_slider_cv import segment
from scripts import check_len_lfo_analog_threshold as worker

FRACTIONS=(0.,.25,.5,.75,1.)
SOURCE_R=(0.,1000.)
LOADS=(10000.,100000.,1000000.)
INPUTS=((1.,0.),(0.,1.),(5.,5.),(5.,-5.))
PROBES=("left","right","first","second","out")
A=1e6
LIMIT=1e-4

def deck(f,rs,load,inputs,*,wrong=False):
    l,r=inputs
    return ["Conditional grounded-wiper loaded blend",f"Vleft l 0 {l:.17g}",f"Vright r 0 {r:.17g}",
            f"Rleft l left {100000+rs:.17g}",f"Rright r right {100000+rs:.17g}",
            segment("potleft","left","0",100000*f),segment("potright","right","0",100000*(1-f)),
            "Rsumleft left sum1 100k","Rsumright right sum1 100k","Rf1 first sum1 100k",
            f"Efirst first 0 0 sum1 {A:.17g}","Rsecond first sum2 100k",
            "Rf2 second sum2 "+("100k"if wrong else "220k"),f"Esecond second 0 0 sum2 {A:.17g}",
            "Rseries second out 1k",f"Rload out 0 {load:.17g}",".op",".end"]

def reference(f,rs,load,inputs):
    def divider(p,v):
        effective=0. if p==0 else 1/(1/p+1/100000)
        return v*effective/(100000+rs+effective)
    left=divider(100000*f,inputs[0]);right=divider(100000*(1-f),inputs[1])
    first=-left-right;second=-2.2*first
    return [left,right,first,second,second*load/(load+1000)]

def run(lines):
    p=subprocess.run([sys.executable,"-m","scripts.check_bmc062_loaded_blend","--worker"],
        input=json.dumps(lines),text=True,capture_output=True,cwd=ROOT,check=True,timeout=30)
    return json.loads(p.stdout)

def measure(directory):
    source=intake(directory)
    if source["manual_partial_visual"]["each_summer_input_ohm"]!=100000 or source["source_documented_correct_second_feedback_ohm"]!=220000:
        raise ValueError("Original visual boundary differs")
    rows=[]
    for f,rs,l,inputs in itertools.product(FRACTIONS,SOURCE_R,LOADS,INPUTS):
        want=reference(f,rs,l,inputs);actual=run(deck(f,rs,l,inputs))["values"]
        err=float(max(abs(np.asarray(actual)-want)))
        rows.append({"electrical_fraction_from_left_ground":f,"hypothetical_source_resistance_ohm":rs,
                     "hypothetical_output_load_ohm":l,"forced_input_pair_V":inputs,"actual_V":actual,
                     "independent_ideal_V":want,"max_error_V":err,"pass":err<=LIMIT})
    bad=run(deck(.5,0.,100000.,(1.,0.),wrong=True))["values"]
    neg=float(max(abs(np.asarray(bad)-reference(.5,0.,100000.,(1.,0.)))))
    if neg<=LIMIT:raise ValueError("First-run silkscreen feedback substitution escaped")
    return {"scope":"original_BMC062_visible_loaded_blend_conditional_ideal_DC",
            "probes":PROBES,"hypothetical_finite_gain":A,"limit":LIMIT,
            "cases":len(rows),"passes":sum(r["pass"]for r in rows),"rows":rows,
            "loaded_endpoint_divider_V_per_V":reference(1.,0.,1e6,(1.,0.))[0],
            "loaded_midpoint_divider_V_per_V":reference(.5,0.,1e6,(1.,0.))[0],
            "wrong_second_feedback_100k_error_V":neg,"actual_installed_feedback_ohm":None,
            "actual_TL074_pot_orientation_and_end_resistance_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path);p.add_argument("--worker",action="store_true");a=p.parse_args()
    if a.worker:worker.PROBES=PROBES;print(json.dumps(worker.worker(json.load(sys.stdin)),allow_nan=False))
    elif a.directory:print(json.dumps(measure(a.directory),sort_keys=True,separators=(",",":"),allow_nan=False))
    else:p.error("Require exact original source")
