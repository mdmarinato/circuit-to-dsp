"""Hold out new source/load/frequency combinations after proper impedance fit.

Evaluate the stable proper correction using its own normalization scale.
Do not merge high-degree polynomials across the signal and impedance scales,
or use a frequency-point pass to waive continuous stability.
"""
import argparse
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_adder_signal_reference import checked_source,model_bytes,TL072_SHA,TL074_SHA,deck,PROBES,LOADS
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.check_len_adder_fit import evaluate,LIMITS
from scripts.check_len_adder_source_loading import correction as source_correction
from scripts.check_len_adder_output_loading import correction as direct_correction
from scripts.check_len_adder_load_stability import load_transfer
from scripts.check_len_adder_proper_impedance import evaluate as impedance_response,SCALE_HZ
from scripts.spice_decks import ac_responses

FREQS=(275,900,3500,8500,16000,32000)
BOUNDARIES=((470,5600,100000),(4700,220000,82000),(47000,47000,6800))
FIT=ROOT/"database/source-revision-audits/len-adder-fit-204.json"
ZFIT=ROOT/"database/source-revision-audits/len-adder-proper-impedance-217.json"


def evaluate_load(correction,f):
    if correction["status"] not in ("stable","identity"):raise ValueError("Unstable load correction.")
    s=1j*np.asarray(f,dtype=float)/SCALE_HZ
    return np.polynomial.polynomial.polyval(s,correction["numerator"])/np.polynomial.polynomial.polyval(s,correction["denominator"])


def measure(m74,m72):
    fits={(r["rail_v"],r["driver"]):r["fit"] for r in json.loads(FIT.read_text())["results"]
          if r["denominator_order"]==3 and r["holdout_pass"]}
    zr=json.loads(ZFIT.read_text())
    if set(FREQS)&(set(zr["training_hz"])|set(zr["heldout_hz"])):
        raise ValueError("Independent composition frequencies overlap proper impedance fit.")
    z={(r["rail_v"],r["output"]):r["fit"] for r in zr["results"] if r["order"]==4 and r["qualified_for_discrete_study"]}
    if len(z)!=4:raise ValueError("Missing proper globally stable port fit.")
    variants={}
    for i,(src,l1,l2) in enumerate(BOUNDARIES):
        if l1 not in zr["load_grid"]["1"] or l2 not in zr["load_grid"]["2"]:
            raise ValueError("Unreviewed load boundary.")
        for rail in (12,15):
            for driver in range(1,7):
                variants[f"{i}-{rail}-{driver}"]=deck(m74,m72,(True,)*6,driver,rail,source_ohm=src,loads=(l1,l2))
    actual=ac_responses(variants,FREQS,probes=PROBES)
    rows=[]
    for i,(src,l1,l2) in enumerate(BOUNDARIES):
        for rail in (12,15):
            for driver in range(1,7):
                side=(driver-1)//3+1;load=(l1,l2)[side-1]
                y=np.asarray(actual[f"{i}-{rail}-{driver}"])
                frozen=evaluate(fits[rail,driver],FREQS)
                c=load_transfer(z[rail,side],LOADS[side-1],load)
                b=evaluate_load(c,FREQS)
                d=direct_correction(impedance_response(z[rail,side],FREQS),LOADS[side-1],load)
                algebra=float(np.max(abs(b-d)))
                if algebra>1e-12:raise ValueError("Loaded polynomial and point relation differ.")
                a=source_correction(src)
                idle=float(np.max(abs(y[:,2-side])))
                row={"source_ohm":src,"loads_ohm":[l1,l2],"rail_v":rail,"driver":driver,"output":side,
                     "load_stability":c["status"],"max_relation_abs_error":algebra,"max_idle_v":idle}
                for k,pred in (("frozen",frozen),("proper_combined",frozen*a*b)):
                    ratio=pred/y[:,side-1]
                    g=float(np.max(abs(20*np.log10(abs(ratio)))));p=float(np.max(abs(np.angle(ratio,deg=True))))
                    row[k]={"max_gain_error_db":g,"max_phase_error_deg":p,
                            "pass":g<=LIMITS[0] and p<=LIMITS[1] and idle<=1e-12}
                rows.append(row)
    return {"scope":"stable_proper_composed_source_load_AC_holdout_only","frequency_hz":FREQS,
            "boundaries":BOUNDARIES,"limits_db_deg":LIMITS,"proper_impedance_scale_hz":SCALE_HZ,
            "basis_cases":len(rows),"AC_output_observations":len(rows)*len(FREQS)*2,"results":rows,
            "whole_circuit_DSP_qualified":False,"original_vendor_model_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl074",type=Path,required=True);p.add_argument("--tl072",type=Path,required=True)
    a=p.parse_args();checked_source(a.directory)
    m74=translate_linear_poly(model_bytes(a.tl074,TL074_SHA));m72=translate_linear_poly(model_bytes(a.tl072,TL072_SHA))
    print(json.dumps(measure(m74,m72),indent=2,allow_nan=False))
