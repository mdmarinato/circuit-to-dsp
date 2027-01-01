"""Conditional original visible standard blend with translated TL074 family model."""
import argparse,itertools,json,sys
from hashlib import sha256
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_bmc062_intake import pinned
from scripts.check_bmc062_loaded_blend import deck,reference,PROBES,A
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.spice_decks import ac_responses

POSITIONS=(0.,.5,1.)
RAILS=(12.,15.)
LOADS=(10000.,100000.)
VECTORS=((1.,0.),(0.,1.),(1.,1.),(1.,-1.))
FREQS=(20,100,440,1000,5000,10000,20000,40000,60000)
DB_LIMIT=.1
PHASE_LIMIT=2.
NULL_LIMIT=.001
PRIOR_SHA="a58ffc8686242c50a3cce65d3b2e5366a44c26d5aa3f4be3a09d857d5fbb22ac"

def translated(model,f,rail,load,inputs):
    rows=deck(f,0.,load,inputs)[1:-2]
    rows=[r for r in rows if not r.startswith(("Vleft ","Vright ","Efirst ","Esecond "))]
    left,right=inputs
    return "\n".join([".netlist",f"Vleft l 0 AC {abs(left)} {180 if left<0 else 0}",
              f"Vright r 0 AC {abs(right)} {180 if right<0 else 0}",*rows,
              f"Vplus vp 0 {rail}",f"Vminus vn 0 {-rail}",
              "Xfirst 0 sum1 vp vn first TL074","Xsecond 0 sum2 vp vn second TL074",
              *model.strip().splitlines(),".end",""])

def compare(o,w):
    if w==0:
        err=float(abs(o));return {"null_error_V_per_V":err,"error_db":None,"error_deg":None,"pass":err<=NULL_LIMIT}
    ratio=o/w
    if ratio==0:return {"null_error_V_per_V":None,"error_db":None,"error_deg":None,"pass":False}
    db=float(abs(20*np.log10(abs(ratio))));phase=float(abs(np.angle(ratio,deg=True)))
    return {"null_error_V_per_V":None,"error_db":db,"error_deg":phase,"pass":db<=DB_LIMIT and phase<=PHASE_LIMIT}

def measure(directory,tl074):
    pinned(directory)
    prior=(ROOT/"database/source-revision-audits/bmc062-loaded-blend-656.json").read_bytes()
    if sha256(prior).hexdigest()!=PRIOR_SHA:raise ValueError("Earlier ideal receipt differs")
    model=translate_linear_poly(model_bytes(tl074,TL074_SHA))
    cond=list(itertools.product(POSITIONS,RAILS,LOADS,VECTORS))
    results=ac_responses({str(i):translated(model,*c)for i,c in enumerate(cond)},FREQS,probes=PROBES)
    rows=[]
    for i,(f,rail,load,inputs)in enumerate(cond):
        want=reference(f,0.,load,inputs)
        for freq,actual in zip(FREQS,results[str(i)]):
            checks=[compare(o,w)for o,w in zip(actual,want)]
            rows.append({"electrical_fraction_from_left_ground":f,"rail_magnitude_V":rail,
                         "hypothetical_output_load_ohm":load,"forced_input_vector":inputs,"frequency_Hz":freq,
                         "actual_complex_V_per_V":[[z.real,z.imag]for z in actual],
                         "independent_ideal_V_per_V":want,"observation_checks":checks,"pass":all(c["pass"]for c in checks)})
    return {"scope":"original_visible_BMC062_loaded_blend_TL074_family_conditional_AC",
            "manufacturer_model_sha256":TL074_SHA,"prior_ideal_receipt_sha256":PRIOR_SHA,
            "limits":{"db":DB_LIMIT,"phase_deg":PHASE_LIMIT,"null_V_per_V":NULL_LIMIT},
            "probes":PROBES,"cases":len(rows),"passes":sum(r["pass"]for r in rows),
            "observation_passes":sum(c["pass"]for r in rows for c in r["observation_checks"]),
            "null_observations":sum(c["null_error_V_per_V"]is not None for r in rows for c in r["observation_checks"]),
            "null_observation_passes":sum(c["null_error_V_per_V"]is not None and c["pass"]for r in rows for c in r["observation_checks"]),
            "rows":rows,"actual_TL074_grade_and_installed_feedback_and_pot_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);p.add_argument("--tl074",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
