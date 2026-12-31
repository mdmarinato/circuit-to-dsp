"""Fresh disjoint holdout of the exact separate compensated-state candidate."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_filter2_high_rate_compensated import measure,FRESH_COMP_TONES,HOLDOUT_TONES
from scripts.check_len_filter2_high_rate_native import TONES
from scripts.check_len_filter2_output_fit import TRAIN,HOLDOUT
from scripts.check_len_filter2_fit_holdout import FREQS
PRIOR_SHA="3ec1557ffee0c7a48718526b95a94ccb6660b0a1f0bf379a94e0fad2084dad6f"


def holdout(directory,model_path):
    raw=(ROOT/"database/source-revision-audits/len-filter2-high-rate-compensated-435.json").read_bytes()
    if sha256(raw).hexdigest()!=PRIOR_SHA:raise ValueError("Exact prior candidate differs.")
    prior=json.loads(raw)
    if {f for fs in FRESH_COMP_TONES for f in fs} & ({f for fs in TONES+HOLDOUT_TONES for f in fs}|set(TRAIN)|set(HOLDOUT)|set(FREQS)):
        raise ValueError("Holdout is not independent of earlier grids.")
    result=measure(directory,model_path,tones=FRESH_COMP_TONES)
    for old,new in zip(prior["hosts"],result["hosts"]):
        if (old["mode"],old["factor"])!=(new["mode"],new["factor"]):raise ValueError("Population differs.")
        for key in ("source_sha256","generated_cpp_sha256","generated_header_sha256","compiler"):
            if old["identity"][key]!=new["identity"][key]:raise ValueError("Exact compensated kernel changed.")
    return {"scope":"actual_causal_compensated_state_fresh_nominal_holdout",
            "prior_receipt_sha256":PRIOR_SHA,"fresh_tones_hz":FRESH_COMP_TONES,
            "result":result,"original_refusals_retained":True,
            "real_time_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--directory",type=Path,required=True);p.add_argument("--tl074",type=Path,required=True);a=p.parse_args()
    print(json.dumps(holdout(a.directory,a.tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
