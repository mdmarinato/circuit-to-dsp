"""Timing capacitor under forced comparator waveform and unknown internal drive resistance."""
import itertools
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
import numpy as np
from scipy.integrate import solve_ivp
ROOT=Path(__file__).resolve().parents[1]
RATE=2000
FRAMES=4096
C=10e-6
R=100000.
DROP=.7
LIMIT=1e-3
def stimulus(rail,hold):
    x=np.zeros(FRAMES);x[1:hold+1]=rail;x[hold+1:]=-rail
    return x
def reference(x,rs):
    t=np.arange(len(x))/RATE
    def deriv(a,y):
        v=y[0];u=np.interp(a,t,x);i=max((u-DROP-v)/rs,0.)
        return [(i-v/R)/C]
    v=solve_ivp(deriv,(0,t[-1]),[0.],t_eval=t,method="Radau",max_step=1/RATE,rtol=1e-9,atol=1e-11)
    if not v.success:raise ValueError(v.message)
    return v.y[0]
def actual(x,rs):
    d=["BMC070 timing capacitor forced drive conditional diode","Vin in 0 PWL("]
    d.extend(f"+ {i/RATE:.16g} {v:.16g}"for i,v in enumerate(x))
    d.extend(["+ )",f"Bcharge in timing I=max((v(in)-{DROP}-v(timing))/{rs},0)","Ctiming timing 0 10u","Rbleed timing 0 100k",
              ".options reltol=1e-8 abstol=1e-14 vntol=1e-10",".end",""])
    req={"deck":"\n".join(d),"stimulus":x.tolist(),"sample_rate":RATE,"probes":["timing"],"sweep":False}
    p=subprocess.run([sys.executable,"-m","scripts.spice_transient_worker"],input=json.dumps(req),text=True,capture_output=True,cwd=ROOT,check=True,timeout=180)
    a=np.asarray(json.loads(p.stdout)["audio"]["timing"])
    if a.shape!=x.shape or not np.isfinite(a).all():raise ValueError("Incomplete trace")
    return a
def measure():
    rows=[]
    for rail,rs,hold in itertools.product((12.,15.),(10.,100.,1000.),(10,100)):
        x=stimulus(rail,hold);w=reference(x,rs);a=actual(x,rs);e=float(np.max(abs(a-w)))
        current=np.maximum((x-DROP-a)/rs,0.)
        rows.append({"forced_rail_v":rail,"imposed_drive_series_ohm":rs,"hold_samples":hold,"max_error_v":e,"numeric_pass":e<=LIMIT,
                     "sampled_peak_charge_a":float(np.max(current)),"timing_peak_v":float(np.max(a)),"final_timing_v":float(a[-1]),
                     "sampled_over_10mA_diagnostic_count":int(np.count_nonzero(current>.01)),
                     "trace_sha256":sha256(a.astype("<f8").tobytes()).hexdigest()})
    return {"scope":"BMC070_original_10uF_100k_timing_path_forced_output_and_generic_charge_branch",
            "rows":rows,"passes":sum(q["numeric_pass"]for q in rows),"rate_hz":RATE,"frames_per_case":FRAMES,"limit_v":LIMIT,
            "imposed_diode_drop_v":DROP,"diagnostic_current_threshold_a":.01,
            "actual_TL074_output_impedance_current_limit_diode_IV_and_duration_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
