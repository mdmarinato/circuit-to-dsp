"""Isolate fresh causal low-frequency refusals using identical direct-rate state kernels."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_filter2_high_rate_native import measure,FRESH_LOW_TONES

DIRECT_SHA="f171cb4eba3ce920af9ce0f6a0afea457bb14f9b49a17e25d09a7bf52a96c0db"
CAUSAL_SHA="add3a581772ccb12e11c56949af16a0c22d2d563f6cc66845bbb8c715e2fd1c0"


def diagnose(directory,model_path):
    def verified(name,sha):
        raw=(ROOT/"database/source-revision-audits"/name).read_bytes()
        if sha256(raw).hexdigest()!=sha:raise ValueError("Prior exact execution receipt differs.")
        return json.loads(raw)
    old=verified("len-filter2-high-rate-native-428.json",DIRECT_SHA)
    causal=verified("len-filter2-high-rate-causal-holdout-431.json",CAUSAL_SHA)["result"]
    result=measure(directory,model_path,tones=FRESH_LOW_TONES)
    for prior,new in zip(old["hosts"],result["hosts"]):
        if (prior["mode"],prior["rate_hz"])!=(new["mode"],new["rate_hz"]):raise ValueError("Host population differs.")
        for key in ("source_sha256","generated_cpp_sha256","generated_header_sha256","compiler"):
            if prior["identity"][key]!=new["identity"][key]:raise ValueError("Actual kernel changed.")
    def key(v):return v["mode"],v["driver"],v["output"],v["hz"]
    direct={key(v):v for v in result["observations"]}
    comparisons=[{"mode":v["mode"],"driver":v["driver"],"output":v["output"],"hz":v["hz"],
                  "causal_absolute":v["absolute"],"causal_wire_relative":v["wire_relative"],
                  "direct":direct[key(v)]}
                 for v in causal["observations"] if not v["absolute"]["pass"] or not v["wire_relative"]["pass"]]
    return {"scope":"actual_direct_high_rate_same_fresh_tones_refusal_attribution",
            "direct_prior_sha256":DIRECT_SHA,"causal_holdout_sha256":CAUSAL_SHA,
            "original_causal_refusals_retained":True,"result":result,"causal_refusal_comparisons":comparisons,
            "actual_resampling_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--directory",type=Path,required=True);p.add_argument("--tl074",type=Path,required=True);a=p.parse_args()
    print(json.dumps(diagnose(a.directory,a.tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
