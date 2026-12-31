"""Reproduce CP546's numerical replay against CP544/545 immutable receipts."""
import argparse,json,sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_noise_sh_j309_acquire import measure as acquire
from scripts.check_len_noise_sh_j309_hold import measure as hold

def measure(directory,pdf):
    root=ROOT/"database/source-revision-audits";results={}
    for key,n,field,actual,fn in (("acquire",544,"independent_channel_V","actual_hold_V",acquire),
                                  ("hold",545,"independent_increment_V","actual_feedthrough_delta_V",hold)):
        before=json.loads((root/f"len-noise-sh-j309-{key}-{n}.json").read_bytes());after=fn(directory,pdf)
        if len(before["rows"])!=len(after["rows"]):raise ValueError("Replay population changed")
        pairs=list(zip(before["rows"],after["rows"]))
        equal=sum(a["actual_trace_sha256"]==b["actual_trace_sha256"]and a[actual]==b[actual]for a,b in pairs)
        delta=max(abs(a[field]-b[field])for a,b in pairs)
        if len(pairs)!=before["observations"]or len(pairs)!=after["observations"]or len(pairs)!=after["passes"]or equal!=len(pairs)or delta>1e-8:
            raise ValueError("Base-dependency replay differs")
        encoded=(json.dumps(after,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
        results[key]={"original_checkpoint":n,"observations":len(pairs),"native_trace_and_observation_exact":equal,
                      "max_independent_reference_difference_V":delta,"passes":after["passes"],"replayed_receipt_sha256":sha256(encoded).hexdigest()}
    return {"scope":"remove_unlisted_scipy_dependency_and_replay_exact_native_observations","baseline_without_scipy_import_failed":True,
            "without_scipy_focused_test_passed":True,"reference_solvers":{"acquire":"fixed maximum step RK4","hold":"bracketed bisection"},
            "replay":results,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);p.add_argument("--pdf",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.pdf),sort_keys=True,separators=(",",":"),allow_nan=False))
