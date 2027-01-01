"""Visible one-channel balance candidate TL074 model; no physical power/phantom claim."""
import argparse,itertools,json,sys
from hashlib import sha256
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_bmc047_intake import pinned
from scripts.check_bmc047_differential_boundary import deck,reference as passive_reference,FREQS
from scripts.check_super_vcas_slider_cv import segment
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.spice_decks import ac_responses

PRIOR_SHA="56b5b9da0dba27dc028cfc28befa59fa609aa6e59784b2553ebfa44ad9bd0736"
FRACTIONS=(0.,.5,1.)
RAILS=(12.,15.)
SOURCE_R=(0.,1000.)
LOADS=(600.,10000.)
SHUNTS=((None,None),(100000.,100000.),(100000.,10000.))
PROBES=("wiper","srcp","srcn","outp","outn")
DB_LIMIT=.1
PHASE_LIMIT=2.
NULL_LIMIT=.001

def translated(model,f,rail,rs,load,shunts):
    legs=deck((1.,-1.),load,shunts).splitlines()[1:-1]
    legs=[r for r in legs if not r.startswith("Vdrive")]
    return "\n".join([".netlist","Vinput input 0 AC 1",segment("source","input","jack",rs),
                       segment("potTop","jack","wiper",100000*(1-f)),segment("potBottom","wiper","0",100000*f),
                       f"Vplus vp 0 {rail}",f"Vminus vn 0 {-rail}",
                       "Xbuffer wiper srcp vp vn srcp TL074",
                       "Rinv srcp minus 10k","Rfeedback srcn minus 10k","Xinvert 0 minus vp vn srcn TL074",
                       *legs,*model.strip().splitlines(),".end",""])

def reference(f,rs,load,shunts,hz):
    gain=f/(1+rs/100000)
    out=passive_reference((gain,-gain),load,shunts,hz)
    return [complex(gain),complex(gain),complex(-gain),out[2],out[3]]

def compare(a,b):
    if b==0:
        n=float(abs(a));return {"null_error":n,"error_db":None,"error_deg":None,"pass":n<=NULL_LIMIT}
    ratio=a/b
    if ratio==0:return {"null_error":None,"error_db":None,"error_deg":None,"pass":False}
    db=float(abs(20*np.log10(abs(ratio))));phase=float(abs(np.angle(ratio,deg=True)))
    return {"null_error":None,"error_db":db,"error_deg":phase,"pass":db<=DB_LIMIT and phase<=PHASE_LIMIT}

def measure(directory,tl074):
    pinned(directory)
    if sha256((ROOT/"database/source-revision-audits/bmc047-differential-boundary-673.json").read_bytes()).hexdigest()!=PRIOR_SHA:
        raise ValueError("Prior passive reference differs")
    model=translate_linear_poly(model_bytes(tl074,TL074_SHA))
    cond=list(itertools.product(FRACTIONS,RAILS,SOURCE_R,LOADS,SHUNTS))
    values=ac_responses({str(i):translated(model,*c)for i,c in enumerate(cond)},FREQS,probes=PROBES)
    rows=[]
    for i,(f,rail,rs,load,shunts)in enumerate(cond):
        for hz,actual in zip(FREQS,values[str(i)]):
            want=reference(f,rs,load,shunts,hz);checks=[compare(a,b)for a,b in zip(actual,want)]
            rows.append({"electrical_fraction":f,"rail_magnitude_V":rail,"hypothetical_source_resistance_ohm":rs,
                         "hypothetical_differential_load_ohm":load,"hypothetical_side_shunts_ohm":shunts,"frequency_Hz":hz,
                         "actual_complex_V_per_V":[[z.real,z.imag]for z in actual],
                         "ideal_complex_V_per_V":[[z.real,z.imag]for z in want],"observation_checks":checks,"pass":all(c["pass"]for c in checks)})
    return {"scope":"original_visible_BMC047_single_template_TL074_family_conditional_AC",
            "manufacturer_model_sha256":TL074_SHA,"prior_passive_receipt_sha256":PRIOR_SHA,
            "limits":{"db":DB_LIMIT,"phase_deg":PHASE_LIMIT,"null_V_per_V":NULL_LIMIT},
            "probes":PROBES,"cases":len(rows),"passes":sum(r["pass"]for r in rows),
            "observation_passes":sum(c["pass"]for r in rows for c in r["observation_checks"]),
            "null_cases":sum(r["electrical_fraction"]==0 for r in rows),
            "null_passes":sum(r["electrical_fraction"]==0 and r["pass"]for r in rows),
            "rows":rows,"actual_TL074_grade_input_taper_capacitor_bias_connector_and_phantom_tolerance_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);p.add_argument("--tl074",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
