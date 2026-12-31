"""Fresh independent sustained signal at predeclared extended settling."""
import argparse,json
from hashlib import sha256
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts import check_len_filter2_direct_causal as c
BASE_SHA="49fbc9d29ee5023e0bc4b49180f6681be566266df4ecdfc9e91a2b3aa26671ae"
TONES=((330,17370),(910,15190))
AMPS=(.02,.015)
PHASES=(-.43,.24)
SETTLE=48000
def measure(directory,model_path):
    raw=(ROOT/"database/source-revision-audits/len-filter2-direct-causal-366.json").read_bytes()
    if sha256(raw).hexdigest()!=BASE_SHA:raise ValueError("Exact original causal receipt differs.")
    original=json.loads(raw)
    if {f for fs in TONES for f in fs}&{f for fs in original["tones_hz"] for f in fs}:raise ValueError("Held-out tone overlap.")
    prior={v["Q_resistance_fraction"]:v["identity"] for v in original["hosts"]}
    old=(c.TONES,c.AMPS,c.PHASES,c.SETTLE)
    try:
        c.TONES,c.AMPS,c.PHASES,c.SETTLE=TONES,AMPS,PHASES,SETTLE
        result=c.measure(directory,model_path)
    finally:c.TONES,c.AMPS,c.PHASES,c.SETTLE=old
    if {v["Q_resistance_fraction"]:v["identity"] for v in result["hosts"]}!=prior:raise ValueError("Exact candidate differs.")
    return {"scope":"fresh_independent_Filter2_causal_extended_settle_holdout_only","original_receipt_sha256":BASE_SHA,
            "fixed_settle_samples":SETTLE,"result":result,"original_refusals_retained":True,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);p.add_argument("--tl074",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074),separators=(",",":"),allow_nan=False))
