"""Circuit-independent relative-warp feasibility on frozen actual holdout."""
import json
from hashlib import sha256
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_filter2_discrete import HOLDOUT_SHA,compare
from scripts.check_len_filter2_fit_holdout import selected,key,FREQS,FIT_SHA
from scripts.check_len_filter2_output_fit import evaluate,LIMITS
RATES=(384000,768000,1536000,3072000,6144000)
UPPER=20000
def scale(rate):
    r=np.tan(np.pi*UPPER/rate)/(np.pi*UPPER/rate)
    return float(2/(1+r)) # opposite equal relative-error endpoints
def measure():
    raw=(ROOT/"database/source-revision-audits/len-filter2-fit-holdout-362.json").read_bytes()
    if sha256(raw).hexdigest()!=HOLDOUT_SHA:raise ValueError("Exact independent holdout differs.")
    actual=json.loads(raw);fits=selected();rows=[]
    for rate in RATES:
        nominal=np.asarray(FREQS);plain=rate/np.pi*np.tan(np.pi*nominal/rate);c=scale(rate)
        for v in actual["rows"]:
            k=key(v);f=fits[k];ref=np.array([complex(*z) for z in v["actual_AC_v"]])
            rows.append({"channel":k[0],"mode":k[1],"frequency_resistance_fraction":k[2],"Q_resistance_fraction":k[3],"internal_rate_hz":rate,
                         "ordinary":compare(evaluate(f,plain),ref),"relative_minimax":compare(evaluate(f,c*plain),ref)})
    return {"scope":"mathematical_only_circuit_independent_relative_frequency_warp_feasibility","fit_receipt_sha256":FIT_SHA,
            "holdout_receipt_sha256":HOLDOUT_SHA,"rates_hz":RATES,"upper_hz":UPPER,"scales":[{"rate_hz":r,"scale":scale(r)} for r in RATES],
            "limits_db_deg":LIMITS,"rows":rows,"actual_resampling_qualified":False,"compiled_DSP_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":print(json.dumps(measure(),separators=(",",":"),allow_nan=False))
