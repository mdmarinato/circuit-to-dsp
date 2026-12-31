"""Fixed earlier fitted Adder holdout against independently varied loads."""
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
from scripts.spice_decks import ac_responses

FREQS=(125,500,1000,5000,10000,20000,40000)
# Fixed source and load variation grid; baseline retained, no fitting on these.
BOUNDARIES=((1000,47000,100000),(100,47000,100000),(10000,47000,100000),
            (1000,10000,10000),(1000,1000000,1000000),(1000,100000,47000))
FIT=ROOT/"database/source-revision-audits/len-adder-fit-204.json"


def measure(m74,m72):
    fits={(r["rail_v"],r["driver"]):r["fit"] for r in json.loads(FIT.read_text())["results"]
          if r["denominator_order"]==3 and r["holdout_pass"]}
    variants={}
    for boundary,(src,l1,l2) in enumerate(BOUNDARIES):
        for rail in (12,15):
            for driver in range(1,7):
                variants[f"{boundary}-{rail}-{driver}"]=deck(m74,m72,(True,)*6,driver,rail,source_ohm=src,loads=(l1,l2))
    actual=ac_responses(variants,FREQS,probes=PROBES)
    result=[]
    for boundary,(src,l1,l2) in enumerate(BOUNDARIES):
        for rail in (12,15):
            for driver in range(1,7):
                side=(driver-1)//3
                y=np.asarray(actual[f"{boundary}-{rail}-{driver}"])
                prediction=evaluate(fits[(rail,driver)],FREQS)
                ratio=prediction/y[:,side]
                g=float(np.max(abs(20*np.log10(abs(ratio)))));p=float(np.max(abs(np.angle(ratio,deg=True))))
                idle=float(np.max(abs(y[:,1-side])))
                result.append({"source_ohm":src,"load_ohm":[l1,l2],"rail_v":rail,"driver":driver,"output":side+1,
                               "max_gain_error_db":g,"max_phase_error_deg":p,"max_idle_v":idle,
                               "pass":g<=LIMITS[0] and p<=LIMITS[1] and idle<=1e-12,
                               "exact_fitted_boundary":bool(src==1000 and (l1,l2)==LOADS)})
    return {"scope":"frozen_translated_vendor_signal_fit_boundary_holdout_only","frequency_hz":FREQS,
            "boundaries":BOUNDARIES,"limits_db_deg":LIMITS,"AC_output_observations":len(result)*len(FREQS)*2,
            "basis_cases":len(result),"results":result,"whole_circuit_DSP_qualified":False,
            "original_vendor_model_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl074",type=Path,required=True);p.add_argument("--tl072",type=Path,required=True)
    a=p.parse_args();checked_source(a.directory)
    m74=translate_linear_poly(model_bytes(a.tl074,TL074_SHA));m72=translate_linear_poly(model_bytes(a.tl072,TL072_SHA))
    print(json.dumps(measure(m74,m72),indent=2,allow_nan=False))
