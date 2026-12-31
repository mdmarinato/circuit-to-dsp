"""Compose independently fitted signal and measured input/output port relations.

Fresh simultaneous source/load/frequency holdouts; no fitting on their values.
Retain frozen, source-only and load-only controls. This is an AC bench
diagnostic, not a compiled device, physical loading or operating rating.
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
from scripts.check_len_adder_output_loading import correction as output_correction
from scripts.check_len_adder_impedance_fit import evaluate as impedance_response
from scripts.spice_decks import ac_responses

FREQS=(175,850,3200,8200,18000,37000)
BOUNDARIES=((680,12000,82000),(6800,8200,33000),(22000,100000,15000))
FIT=ROOT/"database/source-revision-audits/len-adder-fit-204.json"
ZFIT=ROOT/"database/source-revision-audits/len-adder-impedance-fit-214.json"


def measure(m74,m72):
    fits={(r["rail_v"],r["driver"]):r["fit"] for r in json.loads(FIT.read_text())["results"]
          if r["denominator_order"]==3 and r["holdout_pass"]}
    zr=json.loads(ZFIT.read_text())
    if set(FREQS)&(set(zr["training_hz"])|set(zr["heldout_hz"])):
        raise ValueError("Independent composition frequencies overlap impedance fit.")
    impedances={(r["rail_v"],r["output"]):r["fit"] for r in zr["results"]
                if (r["numerator_order"],r["denominator_order"])==(2,1) and r["holdout_pass"]}
    if len(impedances)!=4:raise ValueError("Missing qualified port fit.")
    variants={f"{i}-{rail}-{driver}":deck(m74,m72,(True,)*6,driver,rail,source_ohm=src,loads=(l1,l2))
              for i,(src,l1,l2) in enumerate(BOUNDARIES) for rail in (12,15) for driver in range(1,7)}
    actual=ac_responses(variants,FREQS,probes=PROBES)
    rows=[]
    for i,(src,l1,l2) in enumerate(BOUNDARIES):
        for rail in (12,15):
            for driver in range(1,7):
                side=(driver-1)//3+1;load=(l1,l2)[side-1]
                y=np.asarray(actual[f"{i}-{rail}-{driver}"])
                frozen=evaluate(fits[rail,driver],FREQS)
                a=source_correction(src);b=output_correction(impedance_response(impedances[rail,side],FREQS),LOADS[side-1],load)
                idle=float(np.max(abs(y[:,2-side])))
                row={"source_ohm":src,"loads_ohm":[l1,l2],"rail_v":rail,"driver":driver,"output":side,"max_idle_v":idle}
                for k,pred in (("frozen",frozen),("source_only",frozen*a),("load_only",frozen*b),("combined",frozen*a*b)):
                    ratio=pred/y[:,side-1]
                    g=float(np.max(abs(20*np.log10(abs(ratio)))));p=float(np.max(abs(np.angle(ratio,deg=True))))
                    row[k]={"max_gain_error_db":g,"max_phase_error_deg":p,
                            "pass":g<=LIMITS[0] and p<=LIMITS[1] and idle<=1e-12}
                rows.append(row)
    return {"scope":"independent_combined_source_load_frequency_AC_holdout_only",
            "frequency_hz":FREQS,"boundaries":BOUNDARIES,"limits_db_deg":LIMITS,
            "impedance_fit_order":[2,1],"basis_cases":len(rows),"AC_output_observations":len(rows)*len(FREQS)*2,
            "results":rows,"whole_circuit_DSP_qualified":False,"original_vendor_model_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl074",type=Path,required=True);p.add_argument("--tl072",type=Path,required=True)
    a=p.parse_args();checked_source(a.directory)
    m74=translate_linear_poly(model_bytes(a.tl074,TL074_SHA));m72=translate_linear_poly(model_bytes(a.tl072,TL072_SHA))
    print(json.dumps(measure(m74,m72),indent=2,allow_nan=False))
