"""Visible five-cell conditional ideal BMC049 mixer; compare one-vs-two inversion prose."""
import argparse,itertools,json,subprocess,sys
from hashlib import sha256
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_super_vcas_slider_cv import segment
from scripts.check_bmc049_cell_dc import reference as cell_reference
from scripts import check_len_lfo_analog_threshold as worker

PRIOR="1a4dea22fa374dc864ba598259ca9df0207845f1b0c2fb181c8212fc617244fe"
FRACTIONS=((0.,)*5,(.25,)*5,(.5,)*5,(.75,)*5,(1.,)*5,(0.,.25,.5,.75,1.))
INPUTS=(*tuple(tuple(1. if i==j else 0. for i in range(5)) for j in range(5)),(1.,-1.,2.,-2.,.5),(5.,)*5)
SOURCE_R=(0.,1000.)
LOADS=(10000.,100000.)
PROBES=tuple(f"cell{i}" for i in range(5))+("sum","out")
LIMIT=1e-4
A=1e6

def deck(f,rs,load,x,*,mutant=False):
    lines=["Visible BMC049 five-cell conditional ideal mixer"]
    for i,(p,v) in enumerate(zip(f,x)):
        lines += [f"Vstim{i} stim{i} 0 {v:.17g}",segment(f"source{i}",f"stim{i}",f"terminal{i}",rs),
                  segment(f"top{i}",f"terminal{i}",f"wiper{i}",100000*(1-p)),
                  segment(f"bottom{i}",f"wiper{i}","0",100000*p),
                  f"Rin{i} terminal{i} minus{i} 200k",f"Rfb{i} cell{i} minus{i} 200k",
                  f"Ecell{i} cell{i} 0 wiper{i} minus{i} {A:.17g}",f"Rfeed{i} cell{i} bus 100k"]
    lines += ["Rsumfb sum bus 100k",f"Esum sum 0 0 bus {A:.17g}"]
    if mutant:
        lines += ["Rextra sum extra_minus 100k","Rextrafb extra extra_minus 100k",f"Eextra extra 0 0 extra_minus {A:.17g}",
                  "Rseries extra out 1k"]
    else:lines += ["Rseries sum out 1k"]
    return lines+[f"Rload out 0 {load:.17g}",".op",".end"]

def reference(f,rs,load,x):
    cells=[cell_reference(p,rs,v)[2] for p,v in zip(f,x)]
    s=-sum(cells)
    return cells+[s,s*load/(load+1000)]

def run(lines):
    p=subprocess.run([sys.executable,"-m","scripts.check_bmc049_mixer_dc","--worker"],
                     input=json.dumps(lines),text=True,capture_output=True,cwd=ROOT,check=True,timeout=30)
    return json.loads(p.stdout)["values"]

def measure():
    raw=(ROOT/"database/source-revision-audits/bmc049-cell-dc-690.json").read_bytes()
    if sha256(raw).hexdigest()!=PRIOR:raise ValueError("Exact single-cell receipt differs")
    rows=[]
    for f,rs,load,x in itertools.product(FRACTIONS,SOURCE_R,LOADS,INPUTS):
        want=reference(f,rs,load,x);actual=run(deck(f,rs,load,x))
        err=float(max(abs(np.asarray(actual)-want)))
        # Conservative hypothetical output magnitude guard only; no fitted-device rail model.
        guard=max(abs(v) for v in want)<10
        rows.append({"electrical_fractions":f,"hypothetical_source_resistance_ohm":rs,
                     "hypothetical_load_ohm":load,"forced_input_V":x,"ideal":want,"measured":actual,
                     "max_error_V":err,"numeric_pass":err<=LIMIT,"within_10V_hypothetical_guard":guard})
    f=(0.,)*5;x=(1.,0.,0.,0.,0.)
    mutant=run(deck(f,0.,100000.,x,mutant=True));negative=abs(mutant[-1]-reference(f,0.,100000.,x)[-1])
    if negative<=LIMIT:raise ValueError("Unseen extra inversion escaped")
    return {"scope":"BMC049_visible_five_cell_single_board_conditional_ideal_DC","prior_receipt_sha256":PRIOR,
            "probes":PROBES,"limit_V":LIMIT,"cases":len(rows),"numeric_passes":sum(r["numeric_pass"] for r in rows),
            "within_hypothetical_guard":sum(r["within_10V_hypothetical_guard"] for r in rows),
            "rows":rows,"extra_inversion_mutant_output_error_V":negative,
            "physical_knob_direction_and_actual_board_polarity_qualified":False,"MX_expansion_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--worker",action="store_true");a=p.parse_args()
    if a.worker:
        worker.PROBES=PROBES;print(json.dumps(worker.worker(json.load(sys.stdin)),allow_nan=False))
    else:print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
