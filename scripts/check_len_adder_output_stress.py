"""Disjoint low-output-load stress tests of the previously measured port relation.

Reuse the frozen baseline fit and the signed current-injection receipt without
refitting or remeasuring impedance on the stress loads. This is a translated
linear AC reference only, not an operating-rating or hardware test.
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
from scripts.check_len_adder_output_loading import correction,FREQS,FIT
from scripts.spice_decks import ac_responses

STRESS_LOADS=((8200,12000),(15000,6800),(5600,18000))
PORT=ROOT/"database/source-revision-audits/len-adder-output-loading-212.json"


def measure(m74,m72):
    zreceipt=json.loads(PORT.read_text())
    if tuple(zreceipt["frequency_hz"])!=FREQS or tuple(zreceipt["baseline_loads_ohm"])!=LOADS:
        raise ValueError("Previous port identity differs.")
    if set(STRESS_LOADS)&{tuple(x) for x in zreceipt["heldout_loads_ohm"]}:
        raise ValueError("Stress loads must be disjoint.")
    zs={(v["rail_v"],v["output"]):np.asarray([complex(*x) for x in v["impedance_ohm"]])
        for v in zreceipt["impedance"]}
    fits={(r["rail_v"],r["driver"]):r["fit"] for r in json.loads(FIT.read_text())["results"]
          if r["denominator_order"]==3 and r["holdout_pass"]}
    variants={f"{i}-{rail}-{driver}":deck(m74,m72,(True,)*6,driver,rail,loads=loads)
              for i,loads in enumerate(STRESS_LOADS) for rail in (12,15) for driver in range(1,7)}
    actual=ac_responses(variants,FREQS,probes=PROBES)
    rows=[]
    for i,loads in enumerate(STRESS_LOADS):
        for rail in (12,15):
            for driver in range(1,7):
                side=(driver-1)//3+1
                y=np.asarray(actual[f"{i}-{rail}-{driver}"])
                frozen=evaluate(fits[rail,driver],FREQS)
                idle=float(np.max(abs(y[:,2-side])))
                row={"loads_ohm":loads,"rail_v":rail,"driver":driver,"output":side,"max_idle_v":idle}
                for key,pred in (("frozen",frozen),("corrected",frozen*correction(zs[rail,side],LOADS[side-1],loads[side-1]))):
                    ratio=pred/y[:,side-1]
                    g=float(np.max(abs(20*np.log10(abs(ratio)))));p=float(np.max(abs(np.angle(ratio,deg=True))))
                    row[key]={"max_gain_error_db":g,"max_phase_error_deg":p,
                              "pass":g<=LIMITS[0] and p<=LIMITS[1] and idle<=1e-12}
                rows.append(row)
    return {"scope":"frozen_loaded_impedance_disjoint_low_load_stress_only",
            "source_ohm":1000,"baseline_loads_ohm":LOADS,"stress_loads_ohm":STRESS_LOADS,
            "frequency_hz":FREQS,"limits_db_deg":LIMITS,"basis_cases":len(rows),
            "AC_output_observations":len(rows)*len(FREQS)*2,"results":rows,
            "whole_circuit_DSP_qualified":False,"original_vendor_model_qualified":False,
            "physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl074",type=Path,required=True);p.add_argument("--tl072",type=Path,required=True)
    a=p.parse_args();checked_source(a.directory)
    m74=translate_linear_poly(model_bytes(a.tl074,TL074_SHA));m72=translate_linear_poly(model_bytes(a.tl072,TL072_SHA))
    print(json.dumps(measure(m74,m72),indent=2,allow_nan=False))
