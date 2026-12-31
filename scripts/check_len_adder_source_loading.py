"""Analytical external-source loading correction from the original 1 MΩ inputs.

No fitting against varied source holdouts; preserve original frozen-fit refusals.
The external source resistor is a declared bench boundary, not DUT hardware.
"""
import argparse
import json
import math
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
HOLDOUT_SOURCES=(330,3300,33000)
BASELINE=1000
BIAS_OHM=1000000
FIT=ROOT/"database/source-revision-audits/len-adder-fit-204.json"


def correction(source_ohm):
    if type(source_ohm) not in (int,float) or not math.isfinite(source_ohm) or source_ohm<=0:
        raise ValueError("Require explicit positive finite external source.")
    return (BIAS_OHM+BASELINE)/(BIAS_OHM+source_ohm)


def measure(m74,m72):
    fits={(r["rail_v"],r["driver"]):r["fit"] for r in json.loads(FIT.read_text())["results"]
          if r["denominator_order"]==3 and r["holdout_pass"]}
    variants={f"{src}-{rail}-{driver}":deck(m74,m72,(True,)*6,driver,rail,source_ohm=src,loads=LOADS)
              for src in HOLDOUT_SOURCES for rail in (12,15) for driver in range(1,7)}
    actual=ac_responses(variants,FREQS,probes=PROBES)
    results=[]
    for src in HOLDOUT_SOURCES:
        for rail in (12,15):
            for driver in range(1,7):
                side=(driver-1)//3
                y=np.asarray(actual[f"{src}-{rail}-{driver}"])
                frozen=evaluate(fits[(rail,driver)],FREQS)
                idle=float(np.max(abs(y[:,1-side])))
                row={"source_ohm":src,"rail_v":rail,"driver":driver,"output":side+1,"max_idle_v":idle}
                for k,prediction in (("frozen",frozen),("corrected",frozen*correction(src))):
                    ratio=prediction/y[:,side]
                    g=float(np.max(abs(20*np.log10(abs(ratio)))));p=float(np.max(abs(np.angle(ratio,deg=True))))
                    row[k]={"max_gain_error_db":g,"max_phase_error_deg":p,
                            "pass":g<=LIMITS[0] and p<=LIMITS[1] and idle<=1e-12}
                results.append(row)
    return {"scope":"analytical_source_input_resistor_holdout_only","source_bias_ohm":BIAS_OHM,
            "baseline_source_ohm":BASELINE,"unseen_holdout_sources_ohm":HOLDOUT_SOURCES,
            "fixed_loads_ohm":LOADS,"frequency_hz":FREQS,"limits_db_deg":LIMITS,
            "basis_cases":len(results),"AC_output_observations":len(results)*len(FREQS)*2,
            "results":results,"whole_circuit_DSP_qualified":False,
            "original_vendor_model_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl074",type=Path,required=True);p.add_argument("--tl072",type=Path,required=True)
    a=p.parse_args();checked_source(a.directory)
    m74=translate_linear_poly(model_bytes(a.tl074,TL074_SHA));m72=translate_linear_poly(model_bytes(a.tl072,TL072_SHA))
    print(json.dumps(measure(m74,m72),indent=2,allow_nan=False))
