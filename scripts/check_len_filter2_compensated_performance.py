"""Wall/CPU throughput diagnostic for exact CP436 native experimental hosts.

Timing on one machine is not a DAW deadline guarantee; no real-time or plugin
qualification. The workload includes the full synthesis/resampling/DFT
harness, not a bare callback. Compile time excluded; every timed output must
match the exact prior spectral receipt byte-for-byte.
"""
from hashlib import sha256
import json
from pathlib import Path
import platform
import resource
import statistics
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_filter2_high_rate_compensated import compensated_source
from scripts.check_len_filter2_high_rate_native import CASES,selected,compile_exact,SETTLE_SECONDS,WINDOW_SECONDS
from scripts.check_len_filter2_high_rate_causal import BASE,FRESH_COMP_TONES,harness

PRIOR_SHA="89098319f82184599ff0fabf4d8ba78dcaab741d6cb4efd32859b19dc3ee1922"
REPEATS=3


def cpu_seconds():
    r=resource.getrusage(resource.RUSAGE_CHILDREN)
    return r.ru_utime+r.ru_stime


def measure():
    raw=(ROOT/"database/source-revision-audits/len-filter2-compensated-holdout-436.json").read_bytes()
    if sha256(raw).hexdigest()!=PRIOR_SHA:raise ValueError("Exact prior holdout differs.")
    prior=json.loads(raw)["result"]
    fits=selected();rows=[]
    seconds=SETTLE_SECONDS+WINDOW_SECONDS
    for mode,rate in CASES:
        factor=rate//BASE;host=harness(factor,FRESH_COMP_TONES)
        src=compensated_source(fits,mode,rate)
        expected=next(v for v in prior["hosts"] if v["mode"]==mode)
        timings=[]
        with compile_exact(src,host,rate) as (exe,identity):
            if identity!=expected["identity"]:raise ValueError("Exact compiled benchmark identity differs.")
            for _ in range(REPEATS):
                before_cpu=cpu_seconds();before=time.perf_counter()
                output=subprocess.check_output([str(exe)],timeout=240)
                wall=time.perf_counter()-before;cpu=cpu_seconds()-before_cpu
                if sha256(output).hexdigest()!=expected["observations_sha256"]:
                    raise ValueError("Timed result differs from verified exact holdout.")
                timings.append({"wall_seconds":wall,"child_cpu_seconds":cpu})
        med=statistics.median(v["wall_seconds"] for v in timings)
        rows.append({"mode":mode,"factor":factor,"identity":identity,"input_audio_seconds":seconds,
                     "base_frames":round(seconds*BASE),"output_sha256":expected["observations_sha256"],
                     "timings":timings,"median_wall_seconds":med,"median_audio_seconds_per_wall_second":seconds/med,
                     "median_wall_seconds_per_audio_second":med/seconds})
    return {"scope":"exact_compensated_native_full_harness_throughput_diagnostic_not_realtime",
            "prior_receipt_sha256":PRIOR_SHA,"machine_architecture":platform.machine(),
            "machine_system":platform.system(),"repeat_count":REPEATS,"rows":rows,
            "compiler_time_excluded":True,"audio_device_tested":False,"callback_deadline_tested":False,
            "real_time_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
