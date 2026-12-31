"""Independent extended-settle diagnostic; retain original causal receipt."""
import argparse,json
from hashlib import sha256
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts import check_len_filter2_direct_causal as causal
BASE_SHA="49fbc9d29ee5023e0bc4b49180f6681be566266df4ecdfc9e91a2b3aa26671ae"
def measure(directory,model_path):
    raw=(ROOT/"database/source-revision-audits/len-filter2-direct-causal-366.json").read_bytes()
    if sha256(raw).hexdigest()!=BASE_SHA:raise ValueError("Exact original causal receipt differs.")
    original=json.loads(raw);identity={v["Q_resistance_fraction"]:v["identity"] for v in original["hosts"]}
    results=[]
    old=causal.SETTLE
    try:
        for settle in (24000,48000):
            causal.SETTLE=settle;result=causal.measure(directory,model_path)
            if {v["Q_resistance_fraction"]:v["identity"] for v in result["hosts"]}!=identity:raise ValueError("Exact compiled candidate differs.")
            results.append(result)
    finally:causal.SETTLE=old
    return {"scope":"actual_extended_settle_same_causal_Filter2_candidates_diagnostic_only","original_receipt_sha256":BASE_SHA,
            "original_settle_samples":original["settle_samples"],"unchanged_idle_limit_v":causal.IDLE,"extended":results,
            "original_refusals_retained":True,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);p.add_argument("--tl074",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074),separators=(",",":"),allow_nan=False))
