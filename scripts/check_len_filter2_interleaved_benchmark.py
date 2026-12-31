"""Counterbalanced paired comparison of exact three fixed Filter2 host layouts."""
import itertools,json,platform,statistics,sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_filter2_high_rate_native import CASES,selected,compile_exact,SETTLE_SECONDS,WINDOW_SECONDS
from scripts.check_len_filter2_high_rate_causal import BASE,harness,FRESH_COMP_TONES
from scripts.check_len_filter2_high_rate_compensated import compensated_source
from scripts.check_len_filter2_phase_major import optimized
from scripts.check_len_filter2_interleaved_host import interleaved
from scripts.check_len_filter2_phase_major_benchmark import checked_timed,ACCEPT_MIN_SPEEDUP,PRIOR_SHA
NAMES=("historical","phase_major","interleaved")
ORDERS=tuple(itertools.permutations(NAMES))

def measure():
    raw=(ROOT/"database/source-revision-audits/len-filter2-compensated-holdout-436.json").read_bytes()
    if sha256(raw).hexdigest()!=PRIOR_SHA:raise ValueError("Exact historical receipt differs")
    prior=json.loads(raw)["result"]["hosts"];fits=selected();rows=[]
    for mode,rate in CASES:
        factor=rate//BASE;old_h=harness(factor,FRESH_COMP_TONES);src=compensated_source(fits,mode,rate)
        expected=next(v["observations_sha256"]for v in prior if v["mode"]==mode)
        with compile_exact(src,old_h,rate)as(old,oi),compile_exact(src,optimized(old_h,factor),rate)as(phase,pi),compile_exact(src,interleaved(old_h,factor),rate)as(inter,ii):
            for identity in (pi,ii):
                for k in ("source_sha256","generated_cpp_sha256","generated_header_sha256"):
                    if oi[k]!=identity[k]:raise ValueError("Different compiled core")
            exes=dict(zip(NAMES,(old,phase,inter)))
            for e in exes.values():checked_timed(e,expected)
            triples=[]
            for order in ORDERS:triples.append({"order":order,**{k:checked_timed(exes[k],expected)for k in order}})
        med={k:statistics.median(v[k]["wall_seconds"]for v in triples)for k in NAMES}
        cpu={k:statistics.median(v[k]["child_cpu_seconds"]for v in triples)for k in NAMES}
        speedups={k:med["historical"]/med[k]for k in NAMES[1:]}
        rows.append({"mode":mode,"factor":factor,"identities":dict(zip(NAMES,(oi,pi,ii))),"expected_observations_sha256":expected,
                     "counterbalanced_runs":triples,"median_wall_seconds":med,"median_cpu_seconds":cpu,
                     "speedups_vs_historical":speedups,"speedup_target_met":{k:v>=ACCEPT_MIN_SPEEDUP for k,v in speedups.items()},
                     "audio_seconds_per_wall_second":{k:(SETTLE_SECONDS+WINDOW_SECONDS)/v for k,v in med.items()}})
    return {"scope":"counterbalanced_three_layout_exact_fixed_Filter2_host_full_harness_throughput_not_realtime","prior_receipt_sha256":PRIOR_SHA,
            "machine_arch":platform.machine(),"machine_system":platform.system(),"runs_per_host_mode":len(ORDERS),
            "minimum_speedup_target":ACCEPT_MIN_SPEEDUP,"rows":rows,"compiler_time_excluded":True,"audio_device_tested":False,
            "callback_deadline_tested":False,"real_time_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
