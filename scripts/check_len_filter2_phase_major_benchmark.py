"""Paired end-to-end timing of exact historical and phase-major hosts."""
import argparse,json,subprocess,sys,time,statistics,platform,resource
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_filter2_high_rate_native import CASES,selected,compile_exact,SETTLE_SECONDS,WINDOW_SECONDS
from scripts.check_len_filter2_high_rate_causal import BASE,harness,FRESH_COMP_TONES
from scripts.check_len_filter2_high_rate_compensated import compensated_source
from scripts.check_len_filter2_phase_major import optimized
from scripts.check_len_filter2_compensated_performance import PRIOR_SHA
REPEATS=5
ACCEPT_MIN_SPEEDUP=1.10

def cpu_seconds():
    r=resource.getrusage(resource.RUSAGE_CHILDREN)
    return r.ru_utime+r.ru_stime

def checked_timed(exe,expected):
    c=cpu_seconds();t=time.perf_counter()
    raw=subprocess.check_output([str(exe)],timeout=240)
    wall=time.perf_counter()-t;cpu=cpu_seconds()-c
    if sha256(raw).hexdigest()!=expected:raise ValueError("Timed output differs from historical verified observations")
    return {"wall_seconds":wall,"child_cpu_seconds":cpu}

def measure():
    raw=(ROOT/"database/source-revision-audits/len-filter2-compensated-holdout-436.json").read_bytes()
    if sha256(raw).hexdigest()!=PRIOR_SHA:raise ValueError("Exact historical receipt differs")
    prior=json.loads(raw)["result"]["hosts"];fits=selected();rows=[]
    for mode,rate in CASES:
        factor=rate//BASE;old_h=harness(factor,FRESH_COMP_TONES);new_h=optimized(old_h,factor)
        src=compensated_source(fits,mode,rate)
        expected=next(v["observations_sha256"]for v in prior if v["mode"]==mode)
        with compile_exact(src,old_h,rate) as (old,oi),compile_exact(src,new_h,rate) as (new,ni):
            for k in ("source_sha256","generated_cpp_sha256","generated_header_sha256"):
                if oi[k]!=ni[k]:raise ValueError("Different compiled core")
            exes={"historical":old,"phase_major":new}
            # One untimed subprocess per host; identical verified stimulus thereafter.
            for e in exes.values():checked_timed(e,expected)
            paired=[]
            for i in range(REPEATS):
                order=("historical","phase_major") if i%2==0 else ("phase_major","historical")
                vals={name:checked_timed(exes[name],expected)for name in order}
                paired.append({"order":order,**vals})
        ow=statistics.median(v["historical"]["wall_seconds"]for v in paired)
        nw=statistics.median(v["phase_major"]["wall_seconds"]for v in paired)
        oc=statistics.median(v["historical"]["child_cpu_seconds"]for v in paired)
        nc=statistics.median(v["phase_major"]["child_cpu_seconds"]for v in paired)
        speed=ow/nw;seconds=SETTLE_SECONDS+WINDOW_SECONDS
        rows.append({"mode":mode,"factor":factor,"historical_identity":oi,"phase_major_identity":ni,"paired_runs":paired,
                     "expected_observations_sha256":expected,"historical_median_wall_seconds":ow,"phase_major_median_wall_seconds":nw,
                     "historical_median_cpu_seconds":oc,"phase_major_median_cpu_seconds":nc,"wall_speedup":speed,
                     "historical_audio_seconds_per_wall_second":seconds/ow,"phase_major_audio_seconds_per_wall_second":seconds/nw,
                     "minimum_speedup_met":speed>=ACCEPT_MIN_SPEEDUP})
    return {"scope":"one_machine_paired_exact_fixed_host_full_harness_throughput_not_realtime","prior_receipt_sha256":PRIOR_SHA,
            "machine_arch":platform.machine(),"machine_system":platform.system(),"paired_runs_per_mode":REPEATS,
            "minimum_speedup_target":ACCEPT_MIN_SPEEDUP,"rows":rows,"compiler_time_excluded":True,"audio_device_tested":False,
            "callback_deadline_tested":False,"real_time_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
