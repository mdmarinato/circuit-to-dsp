"""Frozen 3/4 fit mapping-rate diagnostic, not a compiled host.

Use nominal independent actual translated AC at new audio-band points.
Changing only the internal mathematical rate bounds nominal warping;
no claim of feasible CPU, causal resampling or physical fidelity.
"""
import argparse
import itertools
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_mixer2_fit_holdout import qualified_fits
from scripts.check_len_mixer2_signal_fit import evaluate,TRAIN,HOLDOUT,LIMITS
from scripts.check_len_mixer2_vendor_open import vendor_deck,source_review,model_bytes,TL074_SHA,translate_linear_poly,ac_responses,FRACTIONS

RATES=(384000,768000,1536000,3072000,6144000)
FREQS=(75,315,910,2300,6200,14300,20000)


def measure(directory,model_path):
    if source_review(directory)["coverage"]["observed_contact_count"]!=226:raise ValueError("Exact source ledger differs.")
    if set(FREQS)&(set(TRAIN)|set(HOLDOUT)):raise ValueError("Independent reference grid overlaps original fit grid.")
    fits=qualified_fits();model=translate_linear_poly(model_bytes(model_path,TL074_SHA))
    cases=list(itertools.product((12,15),FRACTIONS,(False,True),range(6)))
    refs=ac_responses({str(i):vendor_deck(model,(True,)*6,patched,q,drv,rail)
                       for i,(rail,q,patched,drv) in enumerate(cases)},FREQS,probes=("out1","out2"))
    rows=[]
    for rate in RATES:
        mapped=rate/np.pi*np.tan(np.pi*np.asarray(FREQS)/rate)
        for i,(rail,q,patched,drv) in enumerate(cases):
            ref=np.asarray(refs[str(i)])
            for j,port in enumerate(("out1","out2")):
                key=(rail,q,patched,drv,port)
                if key not in fits:continue
                p=evaluate(fits[key],mapped);target=ref[:,j]
                ratio=p/target
                gain=np.abs(20*np.log10(abs(ratio)));phase=np.abs(np.angle(ratio,deg=True))
                rows.append({"rate":rate,"rail_v":rail,"pot_resistance_fractions":q,"output1_patched":patched,"driver":drv,
                             "port":port,"max_gain_error_db":float(np.max(gain)),"max_phase_error_deg":float(np.max(phase)),
                             "passed":int(np.count_nonzero((gain<=LIMITS[0])&(phase<=LIMITS[1]))),"observations":len(FREQS),
                             "refused_hz":[f for f,g,p in zip(FREQS,gain,phase) if g>LIMITS[0] or p>LIMITS[1]]})
    return {"scope":"frozen_open_detector_mixer2_nominal_rate_warp_diagnostic_not_compiled","frequency_hz":FREQS,"rates":RATES,
            "basis_cases":len(cases),"actual_AC_output_observations":len(cases)*len(FREQS)*2,
            "limits_db_deg":LIMITS,"results":rows,"compiled_host_qualified":False,"actual_detector_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl074",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074),separators=(",",":"),allow_nan=False))
