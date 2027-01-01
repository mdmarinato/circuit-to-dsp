"""Conditional PIC acquisition RC with source external capacitor, not firmware."""
import argparse
import itertools
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from scipy.linalg import expm
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from circuit2dsp.spice_runtime import load_spice
RS=1000.
RI=8000.
CH=10e-12
CP=5e-12
EXT=10e-9
TIMES=np.array([.1,.25,.5,1,2,4,6,10,20])*1e-6
LIMIT=1e-5
HALF_LSB=5/2047
def reference(v,held,ext):
    ca=CP+ext
    m=np.array([[-(1/RS+1/RI)/ca,1/RI/ca],[1/RI/CH,-1/RI/CH]])
    return np.array([v+expm(m*t)@np.array([0.,held-v])for t in TIMES])
def worker(req):
    lib=load_spice();lib.ngSpice_Init(*([None]*7))
    def cmd(v):
        if lib.ngSpice_Command(v.encode()):raise RuntimeError("SPICE command failed")
    v=req["v"];held=req["held"];ext=req["ext"]
    lines=["BMC116 isolated conditional sampling capacitor",f"Vdrive drive 0 {v}",f"Rsource drive adc {RS}",f"Rinternal adc hold {RI}",
           f"Cpin adc 0 {CP}",f"Chold hold 0 {CH}",f".ic v(adc)={v} v(hold)={held}",
           ".options reltol=1e-9 abstol=1e-15 vntol=1e-11"]
    if ext:lines.append(f"Cexternal adc 0 {ext}")
    with TemporaryDirectory() as td:
        p=Path(td);(p/"in.cir").write_text("\n".join(lines+[".end",""]));out=p/"out.txt"
        cmd(f"source {p/'in.cir'}");cmd("set numdgt=16");cmd("tran 2n 20u 0 2n uic");cmd(f"wrdata {out} v(adc) v(hold)")
        a=np.loadtxt(out)
    if a.ndim!=2 or a.shape[1]!=4 or not np.isfinite(a).all()or a[-1,0]<TIMES[-1]-1e-12 or not np.all(np.diff(a[:,0])>0):raise ValueError("Incomplete conditional trace")
    t=np.r_[0.,a[:,0]]
    return np.column_stack([np.interp(TIMES,t,np.r_[v,a[:,1]]),np.interp(TIMES,t,np.r_[held,a[:,3]])]).tolist()
def actual(v,held,ext):
    p=subprocess.run([sys.executable,"-m","scripts.check_bmc116_adc_acquisition","--worker"],input=json.dumps({"v":v,"held":held,"ext":ext}),text=True,capture_output=True,cwd=ROOT,check=True,timeout=60)
    return np.asarray(json.loads(p.stdout))
def measure():
    rows=[]
    for v,held,ext in itertools.product((1.,2.5,5.),(0.,5.),(EXT,0.)):
        w=reference(v,held,ext);a=actual(v,held,ext);err=float(np.max(abs(a-w)))
        rows.append({"forced_input_v":v,"imposed_prior_hold_v":held,"source_external_cap_f":ext,"actual_v":a.tolist(),"expected_v":w.tolist(),
             "max_error_v":err,"numeric_pass":err<=LIMIT,"hold_within_half_lsb_reference":[bool(abs(x-v)<=HALF_LSB)for x in w[:,1]]})
    return {"scope":"BMC116_conditional_ADC_sampling_capacitor_1k_source_10nF_external_under_explicit_candidate_model",
        "observation_times_s":TIMES.tolist(),"candidate_internal_series_ohm":RI,"candidate_hold_cap_f":CH,"candidate_pin_cap_f":CP,
        "conditional_half_LSB_v":HALF_LSB,"rows":rows,"passes":sum(q["numeric_pass"]for q in rows),"limit_v":LIMIT,
        "actual_PIC_acquisition_schedule_switch_resistance_operating_state_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--worker",action="store_true");a=p.parse_args()
    print(json.dumps(worker(json.load(sys.stdin))if a.worker else measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
