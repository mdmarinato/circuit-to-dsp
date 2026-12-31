"""Direct digital-frequency fitting on frozen actual reference vectors.

The normalized bilinear coordinate is used purely as a stable fitting basis;
training targets are actual nominal-frequency translated AC, not warped analog
values. Independent holdouts from CP361 and CP362 are never refitted.
"""
import json
from hashlib import sha256
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_filter2_output_fit import fit,evaluate,TRAIN,HOLDOUT,ORDERS,LIMITS,SCALE_HZ
from scripts.check_len_filter2_fit_holdout import FIT_SHA,FREQS,key
from scripts.check_len_filter2_discrete import HOLDOUT_SHA,compare
RATES=(48000,96000,192000,384000)
def coordinates(freq,rate):return rate/np.pi*np.tan(np.pi*np.asarray(freq)/rate)
def measure():
    a=(ROOT/"database/source-revision-audits/len-filter2-output-fit-361.json").read_bytes()
    b=(ROOT/"database/source-revision-audits/len-filter2-fit-holdout-362.json").read_bytes()
    if sha256(a).hexdigest()!=FIT_SHA or sha256(b).hexdigest()!=HOLDOUT_SHA:raise ValueError("Exact measured reference receipts differ.")
    train=json.loads(a);hold=json.loads(b)
    independent={key(v):v for v in hold["rows"]};rows=[]
    for case in train["sources"]:
        config=key(case);ta=np.array([complex(*v) for v in case["training_AC_v"]]);ha=np.array([complex(*v) for v in case["holdout_AC_v"]]);hb=np.array([complex(*v) for v in independent[config]["actual_AC_v"]])
        for rate in RATES:
            for n,d in ORDERS:
                candidate=fit(coordinates(TRAIN,rate),ta,n,d)
                row={"channel":config[0],"mode":config[1],"frequency_resistance_fraction":config[2],"Q_resistance_fraction":config[3],"rate_hz":rate,
                     "order":[n,d],"fit":candidate,"two_holdouts_pass":False}
                if candidate["status"]=="fit":
                    r1=compare(evaluate(candidate,coordinates(HOLDOUT,rate)),ha);r2=compare(evaluate(candidate,coordinates(FREQS,rate)),hb)
                    row.update(holdout1=r1,holdout2=r2,two_holdouts_pass=r1["pass"] and r2["pass"])
                rows.append(row)
    return {"scope":"direct_discrete_coordinate_fit_actual_nominal_signal_not_compiled","training_receipt_sha256":FIT_SHA,"independent_holdout_receipt_sha256":HOLDOUT_SHA,
        "rates_hz":RATES,"orders":ORDERS,"scale_hz":SCALE_HZ,"training_hz":TRAIN,"holdout1_hz":HOLDOUT,"holdout2_hz":FREQS,
        "limits_db_deg":LIMITS,"rows":rows,"compiled_DSP_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":print(json.dumps(measure(),separators=(",",":"),allow_nan=False))
