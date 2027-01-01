"""Independent ngspice transient holdouts against compiled fixed ideal hosts."""
import json
import itertools
import sys
from hashlib import sha256
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc101_joined_vult import render,BOUND,RATE,FRAMES,LIMIT
from scripts.check_bmc101_joined_transient import spice,reference,PEAK_BOUND
CASES=((.031,820.,8200.),(.37,6800.,33000.),(.91,18000.,150000.))

def stimulus(kind):
    t=np.arange(FRAMES)/RATE
    if kind=="steps":
        x=np.zeros(FRAMES);x[31:311]=2.7e-5;x[311:700]=-2.1e-5;x[1800:2500]=9e-6;return x
    x=1.2e-5*np.sin(2*np.pi*337*t)+8e-6*np.sin(2*np.pi*5801*t)+4e-6*np.sin(2*np.pi*101*t)
    x[0]=0.;return x

def measure():
    previous=ROOT/"database/source-revision-audits/bmc101-joined-vult-903.json"
    previous_sha=sha256(previous.read_bytes()).hexdigest()
    if previous_sha!="7643386fe6d959edcc81e64d2639242a1da704196da2882c87e764500471cc71":raise ValueError("Prior receipt differs")
    rows=[]
    for case,kind in itertools.product(CASES,("steps","multitone")):
        u=stimulus(kind)
        if np.max(abs(u))>BOUND:raise ValueError("holdout over input guard")
        s,j,c=render(case,u);sp=spice(case,u);want=reference(case,u)
        errs=[float(np.max(abs(x-sp)))for x in (j,c,want)]
        peak=float(max(np.max(abs(x))for x in (j,c,sp,want)))
        rows.append({"case":case,"stimulus":kind,"source_sha256":sha256(s.encode()).hexdigest(),
                     "js_trace_sha256":sha256(j.astype("<f8").tobytes()).hexdigest(),
                     "native_trace_sha256":sha256(c.astype("<f8").tobytes()).hexdigest(),
                     "spice_trace_sha256":sha256(sp.astype("<f8").tobytes()).hexdigest(),
                     "js_spice_error_v":errs[0],"native_spice_error_v":errs[1],"reference_spice_error_v":errs[2],
                     "peak_v":peak,"all_pass":max(errs)<=LIMIT and peak<=PEAK_BOUND})
    return {"scope":"BMC101_fixed_finite_ideal_joined_FOH_holdout_compiled_hosts_direct_ngspice",
            "previous_compiled_receipt_sha256":previous_sha,"rows":rows,"passes":sum(r["all_pass"]for r in rows),
            "frames_per_case":FRAMES,"rate_hz":RATE,"scalar_observations_per_host":len(rows)*FRAMES*4,
            "limit_v":LIMIT,"input_guard_v":BOUND,"peak_guard_v":PEAK_BOUND,
            "actual_hardware_or_plugin_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
