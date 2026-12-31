"""Actual forced finite TL074 timing integrator diagnostic.

Single translated vendor macro with exact 300k timing resistor and one
selected ideal conducting range contact (10n or 470n feedback capacitor),
external imposed rate ramp, ideal rails. No comparator, BJT/LED loading,
shared package, startup or oscillation qualification. UIC and the nominal
and diagnostic rail boundaries are explicit.
"""
import argparse,itertools,json,math,subprocess,sys
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_lfo_analog_topology import measure as topology
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from circuit2dsp.spice_runtime import load_spice

CAPS=(10e-9,470e-9)
RAILS=(12,15)
RATE_V=(-.5,.5)
STEPS=2000
REL_LIMIT=.001
INPUT_LIMIT=1e-9


def case(model,cap,rail,rate):
    if cap not in CAPS or rail not in RAILS or rate not in RATE_V:raise ValueError("Unreviewed forced boundary.")
    # Fixed duration chosen before execution by ideal slope: nominal 1V change.
    duration=300000*cap/abs(rate);rise=duration/100
    return ("Forced LFO translated TL074 integrator\n"
            f"Vplus vp 0 {rail}\nVminus vn 0 {-rail}\n"
            f"Vinput rate 0 PWL(0 0 {rise:.17g} {rate:.17g} {duration:.17g} {rate:.17g})\n"
            f"Rtiming rate sum 300k\nCtiming sum out {cap:.17g} IC=0\n"
            "Xint 0 sum vp vn out TL074\n"+model+"\n.end\n"),duration


def worker(deck,duration):
    if not math.isfinite(duration) or duration<=0:raise ValueError("Invalid duration.")
    lib=load_spice();lib.ngSpice_Init(*([None]*7))
    def command(s):
        if lib.ngSpice_Command(s.encode()):raise RuntimeError("ngspice command refused.")
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/"forced.cir";path.write_text(deck)
        output=Path(tmp)/"trace.txt"
        command(f"source {path}");command("unset wr_singlescale");command("set numdgt=16")
        step=duration/STEPS
        command(f"tran {step:.17g} {duration:.17g} 0 {step:.17g} uic")
        command(f"wrdata {output} v(rate) v(sum) v(out)")
        actual=np.loadtxt(output)
    if actual.ndim!=2 or actual.shape[1]!=6 or not np.isfinite(actual).all():raise ValueError("Incomplete actual transient.")
    t=actual[:,0]
    if not np.all(np.diff(t)>0) or t[-1]<duration-1e-10:raise ValueError("Incomplete time grid.")
    times=np.linspace(duration*.2,duration*.8,1201)
    inputs=np.interp(times,t,actual[:,1]);node=np.interp(times,t,actual[:,3]);out=np.interp(times,t,actual[:,5])
    return {"sample_times":times.tolist(),"rate":inputs.tolist(),"sum":node.tolist(),"out":out.tolist(),
            "raw_points":len(t),"peak_output_v":float(np.max(abs(actual[:,5])))}


def measure(directory,model_path):
    topology(directory);model=translate_linear_poly(model_bytes(model_path,TL074_SHA))
    rows=[]
    for cap,rail,rate in itertools.product(CAPS,RAILS,RATE_V):
        deck,duration=case(model,cap,rail,rate)
        row={"capacitor_f":cap,"diagnostic_rail_v":rail,"forced_rate_v":rate,"duration_s":duration,
             "ideal_slope_v_s":-rate/(300000*cap),"observed":False,"pass":False}
        try:
            p=subprocess.run([sys.executable,"-m","scripts.check_len_lfo_analog_integrator","--worker"],
                input=json.dumps({"deck":deck,"duration":duration}),text=True,capture_output=True,cwd=ROOT,check=True,timeout=45)
            r=json.loads(p.stdout)
            t=np.asarray(r["sample_times"]);out=np.asarray(r["out"]);actual=np.polyfit(t,out,1)[0]
            err=abs(actual/row["ideal_slope_v_s"]-1)
            input_error=float(np.max(abs(np.asarray(r["rate"])-rate)))
            row.update(observed=True,actual_slope_v_s=float(actual),relative_slope_error=float(err),
                       forced_input_max_error_v=input_error,
                       virtual_ground_peak_v=float(np.max(abs(np.asarray(r["sum"])))),peak_output_v=r["peak_output_v"],
                       raw_points=r["raw_points"],pass_=bool(err<=REL_LIMIT and input_error<=INPUT_LIMIT))
            row["pass"]=row.pop("pass_")
        except (OSError,ValueError,subprocess.CalledProcessError,subprocess.TimeoutExpired) as e:
            row["refusal"]=type(e).__name__
        rows.append(row)
    wrong,duration=case(model,CAPS[0],12,.5)
    old=f"Ctiming sum out {CAPS[0]:.17g} IC=0"
    if wrong.count(old)!=1:raise ValueError("Exact timing-cap seam differs.")
    wrong=wrong.replace(old,f"Ctiming sum out {CAPS[1]:.17g} IC=0")
    p=subprocess.run([sys.executable,"-m","scripts.check_len_lfo_analog_integrator","--worker"],
          input=json.dumps({"deck":wrong,"duration":duration}),text=True,capture_output=True,cwd=ROOT,check=True,timeout=45)
    q=json.loads(p.stdout);observed=float(np.polyfit(q["sample_times"],q["out"],1)[0])
    err=abs(observed/(-.5/(300000*CAPS[0]))-1)
    return {"scope":"actual_forced_translated_TL074_integrator_slope_diagnostic_only","relative_slope_limit":REL_LIMIT,
            "input_error_limit_v":INPUT_LIMIT,"negative_control":{"control":"wrong_range_capacitor","relative_slope_error":err,"refused":err>REL_LIMIT},
            "selected_model_sha256":TL074_SHA,"analysis_window_fraction":[.2,.8],"rows":rows,
            "actual_range_switch_qualified":False,"actual_oscillator_startup_qualified":False,
            "oscillation_qualified":False,"original_vendor_model_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path);p.add_argument("--tl074",type=Path);p.add_argument("--worker",action="store_true");a=p.parse_args()
    if a.worker:print(json.dumps(worker(**json.load(sys.stdin)),allow_nan=False))
    elif a.directory and a.tl074:print(json.dumps(measure(a.directory,a.tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
    else:p.error("Require pinned original source and TL074 model.")
