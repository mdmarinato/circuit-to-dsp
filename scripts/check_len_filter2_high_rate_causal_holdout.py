"""Fresh disjoint low/high nominal holdout through unchanged CP430 kernels/FIR."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_filter2_high_rate_causal import measure,TONES,HOLDOUT_TONES
from scripts.check_len_filter2_output_fit import TRAIN,HOLDOUT
from scripts.check_len_filter2_fit_holdout import FREQS

PRIOR_SHA="27aeeafe3a4484744208ed4beae4162342e6d6a5febe26077dd00efeabc3aacd"


def holdout(directory, model_path):
    raw=(ROOT/"database/source-revision-audits/len-filter2-high-rate-causal-430.json").read_bytes()
    if sha256(raw).hexdigest()!=PRIOR_SHA:raise ValueError("Exact prior result differs.")
    prior=json.loads(raw)
    tones={f for fs in HOLDOUT_TONES for f in fs}
    if tones & ({f for fs in TONES for f in fs}|set(TRAIN)|set(HOLDOUT)|set(FREQS)):
        raise ValueError("Fresh holdout is not disjoint.")
    result=measure(directory,model_path,tones=HOLDOUT_TONES)
    for old,new in zip(prior["hosts"],result["hosts"]):
        if (old["mode"],old["factor"])!=(new["mode"],new["factor"]):
            raise ValueError("Host population differs.")
        for k in ("source_sha256","generated_cpp_sha256","generated_header_sha256","compiler"):
            if old["identity"][k]!=new["identity"][k]:raise ValueError("Exact compiled kernel changed.")
        if old["wire_impulse_trace_sha256"]!=new["wire_impulse_trace_sha256"]:
            raise ValueError("Exact prior causal wire control differs.")
    return {"scope":"actual_causal_selected_Filter2_high_rate_fresh_nominal_holdout",
            "prior_receipt_sha256":PRIOR_SHA,"prior_results_retained":True,
            "result":result,"real_time_qualified":False,"whole_circuit_DSP_qualified":False,
            "physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--directory",type=Path,required=True);p.add_argument("--tl074",type=Path,required=True);a=p.parse_args()
    print(json.dumps(holdout(a.directory,a.tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
