"""Conditional mixed-family DC stress test preserving ideal range and numerical guards."""
import argparse,itertools,json,sys,subprocess
from hashlib import sha256
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_bmc049_mixer_candidate_ac import translated,model_bytes,TL074_SHA,TL072_SHA,translate_linear_poly
from scripts.check_bmc049_mixer_dc import reference,PROBES
from scripts import check_len_lfo_analog_threshold as worker

PRIOR="f1c11415af9f36d573d4fd6394f6cc38bab4191965f244f099867102dc761774"
FRACTIONS=((0.,)*5,(.5,)*5,(1.,)*5,(0.,.25,.5,.75,1.))
RAILS=(12.,15.)
LOADS=(10000.,100000.)
VECTORS=((0.,)*5,(1.,)*5,(5.,)*5,(-5.,)*5,(5.,-5.,2.,-2.,1.))
LIMIT=.02

def candidate_deck(f,rail,load,x,m74,m72):
    lines=translated(f,rail,load,x,m74,m72).splitlines()
    raw=["Visible conditional mixed device DC stress"]+[
        line.replace(" AC "," DC ") if line.startswith("Vstim") else line for line in lines[1:-1]]
    return raw+[".op",".end"]

def run(lines):
    p=subprocess.run([sys.executable,"-m","scripts.check_bmc049_mixer_candidate_dc","--worker"],
                     input=json.dumps(lines),text=True,capture_output=True,cwd=ROOT,check=True,timeout=30)
    return json.loads(p.stdout)

def measure(tl074,tl072):
    if sha256((ROOT/"database/source-revision-audits/bmc049-mixer-candidate-ac-692.json").read_bytes()).hexdigest()!=PRIOR:
        raise ValueError("Exact AC candidate receipt differs")
    m74=translate_linear_poly(model_bytes(tl074,TL074_SHA));m72=translate_linear_poly(model_bytes(tl072,TL072_SHA))
    rows=[]
    for f,rail,load,x in itertools.product(FRACTIONS,RAILS,LOADS,VECTORS):
        ideal=reference(f,1000.,load,x)
        actual=run(candidate_deck(f,rail,load,x,m74,m72))["values"]
        error=float(max(abs(np.asarray(actual)-ideal)))
        guard=max(abs(v) for v in ideal)<10
        rows.append({"electrical_fractions":f,"ideal_supply_rail_V":rail,"hypothetical_load_ohm":load,"input_V":x,
                     "ideal":ideal,"candidate_V":actual,"max_error_V":error,"within_10V_hypothetical_guard":guard,
                     "numeric_pass":error<=LIMIT,"pass":guard and error<=LIMIT})
    return {"scope":"BMC049_visible_conditional_mixed_family_DC_stress_not_physical_clipping",
            "prior_receipt_sha256":PRIOR,"manufacturer_model_sha256":{"TL074":TL074_SHA,"TL072":TL072_SHA},
            "hypothetical_source_resistance_ohm":1000,"probes":PROBES,"limit_V":LIMIT,"cases":len(rows),
            "ideal_guard_passes":sum(r["within_10V_hypothetical_guard"] for r in rows),
            "numeric_passes":sum(r["numeric_pass"] for r in rows),"passes":sum(r["pass"] for r in rows),
            "rows":rows,"actual_output_saturation_and_supply_network_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--worker",action="store_true")
    p.add_argument("--tl074",type=Path);p.add_argument("--tl072",type=Path);a=p.parse_args()
    if a.worker:
        worker.PROBES=PROBES;print(json.dumps(worker.worker(json.load(sys.stdin)),allow_nan=False))
    elif a.tl074 and a.tl072:print(json.dumps(measure(a.tl074,a.tl072),sort_keys=True,separators=(",",":"),allow_nan=False))
    else:p.error("Require pinned family models")
