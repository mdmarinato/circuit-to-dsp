"""Original two filter stages with generic conditional clamp, no ADC schedule."""
import itertools
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
import numpy as np
from scipy.integrate import solve_ivp
ROOT=Path(__file__).resolve().parents[1]
RATE=192000
FRAMES=512
TAU=100000*1e-9
CAP=1e-8
LIMIT=1e-4
def stimulus(amp,hold):
    x=np.zeros(FRAMES);x[1:hold+1]=-amp;x[hold+2:2*hold+2]=amp/2
    return x
def reference(x,vf,rd):
    t=np.arange(len(x))/RATE
    def deriv(a,y):
        raw,adc=y
        u=np.interp(a,t,x)
        hi=max((adc-5-vf)/rd,0.);lo=max((-adc-vf)/rd,0.)
        return [(-u-raw)/TAU,((raw-adc)/1000-hi+lo)/CAP]
    v=solve_ivp(deriv,(0,t[-1]),[0.,0.],t_eval=t,method="Radau",rtol=1e-9,atol=1e-11,max_step=1/RATE)
    if not v.success:raise ValueError(v.message)
    return v.y.T
def actual(x,vf,rd):
    lines=["BMC117 source active/passive RC with generic conditional clamp","V5 v5 0 5","Vin in 0 PWL("]
    lines += [f"+ {i/RATE:.16g} {v:.16g}"for i,v in enumerate(x)]
    lines += ["+ )","Rinput in minus 100k","Rfeedback raw minus 100k","Cactive raw minus 1n",
              "Eamp raw 0 0 minus 1e9","Rseries raw adc 1k","Cpassive adc 0 10n",
              f"Bhigh adc v5 I=max((v(adc,v5)-{vf})/{rd},0)",f"Blow 0 adc I=max((-v(adc)-{vf})/{rd},0)",
              ".options reltol=1e-8 abstol=1e-14 vntol=1e-10",".end",""]
    req={"deck":"\n".join(lines),"stimulus":x.tolist(),"sample_rate":RATE,"probes":["raw","adc"],"sweep":False}
    p=subprocess.run([sys.executable,"-m","scripts.spice_transient_worker"],input=json.dumps(req),text=True,capture_output=True,check=True,cwd=ROOT,timeout=180)
    v=json.loads(p.stdout)["audio"];a=np.column_stack((v["raw"],v["adc"]))
    if a.shape!=(len(x),2)or not np.isfinite(a).all():raise ValueError("Incomplete trace")
    return a
def measure():
    rows=[]
    for amp,hold,(vf,rd)in itertools.product((3.,8.),(32,128),((.2,20.),(.35,100.))):
        x=stimulus(amp,hold);w=reference(x,vf,rd);a=actual(x,vf,rd);err=float(np.max(abs(a-w)));z=a[:,1]
        rows.append({"imposed_amplitude_v":amp,"hold_samples":hold,"generic_forward_v":vf,"generic_resistance_ohm":rd,
                     "max_error_v":err,"numeric_pass":err<=LIMIT,"nominal_range_refusal_samples":int(np.count_nonzero((z<0)|(z>5))),
                     "candidate_abs_rating_refusal_samples":int(np.count_nonzero((z<-.3)|(z>5.3))),
                     "trace_sha256":sha256(a.astype("<f8").tobytes()).hexdigest()})
    return {"scope":"BMC117_original_active_and_passive_RC_with_forced_source_and_generic_clamp_cases","rows":rows,
            "passes":sum(q["numeric_pass"]for q in rows),"limit_v":LIMIT,"rate_hz":RATE,"frames_per_case":FRAMES,
            "actual_TL074_fitted_diode_ADC_schedule_and_pitch_law_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
