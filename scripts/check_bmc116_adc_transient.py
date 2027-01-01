"""Conditional source RC and generic clamp transient, no ADC sample schedule."""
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
CAP=1e-8
LIMIT=1e-4
def stimulus(amp,hold):
    x=np.zeros(FRAMES);x[1:hold+1]=amp;x[hold+2:2*hold+2]=-amp/2
    return x
def reference(x,vf,rd):
    t=np.arange(len(x))/RATE
    def deriv(a,y):
        z=y[0];u=np.interp(a,t,x);hi=max((z-5-vf)/rd,0.);lo=max((-z-vf)/rd,0.)
        return [(u-z)/1000/CAP-(hi-lo)/CAP]
    s=solve_ivp(deriv,(0,t[-1]),[0.],t_eval=t,method="Radau",rtol=1e-9,atol=1e-11,max_step=1/RATE)
    if not s.success:raise ValueError(s.message)
    return s.y[0]
def actual(x,vf,rd):
    lines=["BMC116 ADC source RC generic external clamp","V5 v5 0 5","Vin in 0 PWL("]
    lines += [f"+ {i/RATE:.16g} {v:.16g}"for i,v in enumerate(x)]
    lines += ["+ )","Rseries in adc 1k","Cfilter adc 0 10n",
        f"Bhigh adc v5 I=max((v(adc,v5)-{vf})/{rd},0)",f"Blow 0 adc I=max((-v(adc)-{vf})/{rd},0)",
        ".options reltol=1e-8 abstol=1e-14 vntol=1e-10",".end",""]
    request={"deck":"\n".join(lines),"stimulus":x.tolist(),"sample_rate":RATE,"probes":["adc"],"sweep":False}
    p=subprocess.run([sys.executable,"-m","scripts.spice_transient_worker"],input=json.dumps(request),text=True,capture_output=True,check=True,cwd=ROOT,timeout=180)
    y=np.asarray(json.loads(p.stdout)["audio"]["adc"],float)
    if y.shape!=x.shape or not np.isfinite(y).all():raise ValueError("Incomplete trace")
    return y
def measure():
    rows=[]
    for amp,hold,(vf,rd)in itertools.product((3.,8.),(32,128),((.2,20.),(.35,100.))):
        x=stimulus(amp,hold);w=reference(x,vf,rd);a=actual(x,vf,rd);err=float(np.max(abs(a-w)))
        rows.append({"imposed_amplitude_v":amp,"hold_samples":hold,"generic_forward_v":vf,"generic_resistance_ohm":rd,
             "max_error_v":err,"numeric_pass":err<=LIMIT,"nominal_range_refusal_samples":int(np.count_nonzero((a<0)|(a>5))),
             "abs_rating_refusal_samples":int(np.count_nonzero((a<-.3)|(a>5.3))),
             "trace_sha256":sha256(a.astype("<f8").tobytes()).hexdigest()})
    return {"scope":"BMC116_source_1k_10nF_RC_generic_external_clamp_dynamic_boundary",
        "rows":rows,"passes":sum(q["numeric_pass"]for q in rows),"limit_v":LIMIT,"rate_hz":RATE,"frames_per_case":FRAMES,
        "actual_PIC_sample_schedule_input_protection_and_fitted_clamp_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
