"""Exhaustive six-jack normal/plugged small-signal source holdout.

All 64 masks and all six possible basis stimuli are observed separately on
both rails. The previous all-plugged rational fits are read without refitting.
This does not simulate insertion transients or LEDs/power/package coupling.
"""
import argparse
import itertools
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
FIT=ROOT/"database/source-revision-audits/len-adder-fit-204.json"


def measure(m74,m72):
    prior=json.loads(FIT.read_text())
    rows=prior["results"]
    fits={(r["rail_v"],r["driver"]):r["fit"] for r in rows
          if r["denominator_order"]==3 and r["holdout_pass"]}
    if (set(fits)!=set(itertools.product((12,15),range(1,7))) or
            prior["scale_hz"]!=40000 or tuple(prior["fixed_limits_db_deg"])!=LIMITS):
        raise ValueError("Prior fit population incomplete or changed.")
    out=[]
    for rail in (12,15):
        for mask in itertools.product((False,True),repeat=6):
            variants={str(driver):deck(m74,m72,mask,driver,rail) for driver in range(1,7)}
            actual=ac_responses(variants,FREQS,probes=PROBES)
            for driver in range(1,7):
                h=np.asarray(actual[str(driver)])
                side=(driver-1)//3
                row={"rail_v":rail,"mask":"".join(str(int(v)) for v in mask),"driver":driver,
                     "expected_active":mask[driver-1],"active_output":side+1}
                if mask[driver-1]:
                    predicted=evaluate(fits[(rail,driver)],FREQS)
                    err=predicted/h[:,side]
                    g=float(np.max(abs(20*np.log10(abs(err)))))
                    p=float(np.max(abs(np.angle(err,deg=True))))
                    idle=float(np.max(abs(h[:,1-side])))
                    row.update(max_gain_error_db=g,max_phase_error_deg=p,max_idle_v=idle,
                               passed=g<=LIMITS[0] and p<=LIMITS[1] and idle<=1e-12)
                else:
                    idle=float(np.max(abs(h)))
                    row.update(max_idle_v=idle,passed=idle<=1e-12)
                out.append(row)
    return {"scope":"all_jack_masks_translated_vendor_small_signal_holdout_only",
            "nominal_rails_v":[12,15],"loads_ohm":LOADS,"source_ohm":1000,"frequency_hz":FREQS,
            "limits_db_deg":LIMITS,"idle_limit_v":1e-12,"mask_count":64,"basis_cases":len(out),
            "AC_output_observations":len(out)*len(FREQS)*2,
            "active_basis_cases":sum(r["expected_active"] for r in out),
            "pass_basis_cases":sum(r["passed"] for r in out),
            "max_active_gain_error_db":max(r["max_gain_error_db"] for r in out if r["expected_active"]),
            "max_active_phase_error_deg":max(r["max_phase_error_deg"] for r in out if r["expected_active"]),
            "max_idle_v":max(r["max_idle_v"] for r in out),
            "results":out,"whole_circuit_DSP_qualified":False,
            "original_vendor_model_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl074",type=Path,required=True)
    p.add_argument("--tl072",type=Path,required=True)
    a=p.parse_args();checked_source(a.directory)
    m74=translate_linear_poly(model_bytes(a.tl074,TL074_SHA));m72=translate_linear_poly(model_bytes(a.tl072,TL072_SHA))
    print(json.dumps(measure(m74,m72),indent=2,allow_nan=False))
