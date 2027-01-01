"""Conditional source-faithful fixed loop pulse transient and independent poles."""
import argparse,itertools,json,subprocess,sys
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_super_svfs_fixed_ideal_loop import deck,coefficients,GAINS_DB
from scripts.check_super_svfs_fixed_translated_loop import translated_deck
from scripts.check_super_svfs_visual_boundary import measure as visual
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from circuit2dsp.spice_runtime import load_spice
FRACTIONS=(.25,.5,1.)
RATE=96000
DURATION=.05
START=.001
FALL=.004
RISE=.0001
AMP=.01
IDEAL_LIMIT=.0001
TRANSLATED_LIMIT=.001
PROBES=("hp","bp","lp")

def pulse_deck(text):
    marker="Vdrive drive 0 AC 1"
    if text.count(marker)!=1:raise ValueError("Prior input seam differs")
    stimulus=f"Vdrive drive 0 PWL(0 0 {START} 0 {START+RISE} {AMP} {FALL} {AMP} {FALL+RISE} 0 {DURATION} 0)"
    return text.replace(".netlist","Original SVFs conditional fixed-loop transient",1).replace(marker,stimulus,1)

def ideal(db,f,times):
    _,a,b,k,den=coefficients(db,f);p=np.roots(den)
    if not np.all(p.real<0):raise ValueError("Original ideal instability guard")
    numerator=([1.,0.,0.],[-b,-a,0.],[b*b,2*a*b,a*a])
    def integral_step(t,n):
        t=np.maximum(0.,t);dc=n[-1]/den[-1]
        result=dc*t+sum(np.polyval(n,z)/(z*np.polyval(np.polyder(den),z))*np.expm1(z*t)/z for z in p)
        return result.real
    return np.stack([AMP/RISE*(integral_step(times-START,n)-integral_step(times-START-RISE,n)
                              -integral_step(times-FALL,n)+integral_step(times-FALL-RISE,n))for n in numerator],axis=1)

def worker(source):
    lib=load_spice();lib.ngSpice_Init(*([None]*7))
    def cmd(s):
        if lib.ngSpice_Command(s.encode()):raise RuntimeError("Transient refused")
    with TemporaryDirectory()as tmp:
        p=Path(tmp);(p/"tran.cir").write_text(source);out=p/"out.txt"
        cmd(f"source {p/'tran.cir'}");cmd("set numdgt=16");cmd("unset wr_singlescale")
        cmd(f"tran {1/RATE/8:.17g} {DURATION:.17g} 0 {1/RATE/8:.17g}")
        cmd(f"wrdata {out} "+" ".join(f"v({n})"for n in PROBES))
        a=np.loadtxt(out)
    t=a[:,0]
    if a.ndim!=2 or a.shape[1]!=2*len(PROBES)or not np.isfinite(a).all()or not np.all(np.diff(t)>0)or t[-1]<DURATION-1e-10:raise ValueError("Incomplete trace grid")
    times=np.arange(round(DURATION*RATE))/RATE
    y=np.stack([np.interp(times,t,a[:,i])for i in range(1,2*len(PROBES),2)],axis=1)
    return {"values":y.tolist(),"raw_points":len(t),"raw_trace_sha256":sha256(a.astype("<f8").tobytes()).hexdigest()}

def run(text):
    p=subprocess.run([sys.executable,"-m","scripts.check_super_svfs_fixed_loop_transient","--worker"],input=json.dumps(pulse_deck(text)),text=True,capture_output=True,cwd=ROOT,timeout=90)
    if p.returncode:return None
    return json.loads(p.stdout)

def measure(directory,tl074):
    visual(directory);model=translate_linear_poly(model_bytes(tl074,TL074_SHA));times=np.arange(round(DURATION*RATE))/RATE;rows=[]
    for db,f in itertools.product(GAINS_DB,FRACTIONS):
        want=ideal(db,f,times)
        for label,text,limit in (("ideal_native",deck(db,f),IDEAL_LIMIT),("translated_TL074",translated_deck(model,db,f),TRANSLATED_LIMIT)):
            o=run(text)
            if o is None:
                rows.append({"gain_db":db,"RES_fraction":f,"lane":label,"status":"refused","pass":False});continue
            y=np.asarray(o["values"])
            if y.shape!=want.shape:raise ValueError("Exact grid differs")
            baseline=y[0];y=y-baseline
            err=float(np.max(abs(y-want)))
            rows.append({"gain_db":db,"RES_fraction":f,"lane":label,"status":"observed","frames":len(times),"probes":PROBES,
                         "actual_baseline_V":baseline.tolist(),"max_error_V":err,"limit_V":limit,"peak_actual_V":float(np.max(abs(y))),
                         "terminal_abs_V":float(np.max(abs(y[-1]))),"actual_trace_sha256":o["raw_trace_sha256"],
                         "raw_points":o["raw_points"],"pass":err<=limit})
    return {"scope":"conditional_fixed_SVFs_loop_pulse_transient_against_independent_analytic_pole_response",
            "model_sha256":TL074_SHA,"sample_rate_hz":RATE,"duration_s":DURATION,"pulse_amplitude_V":AMP,
            "rise_seconds":RISE,"pulse_rise_start_s":START,"pulse_fall_start_s":FALL,"rows":rows,
            "cases":len(rows),"passes":sum(v["pass"]for v in rows),"unstable_zero_RES_not_simulated":True,
            "actual_V2164_and_zener_laws_qualified":False,"actual_closed_loop_stability_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path);p.add_argument("--tl074",type=Path);p.add_argument("--worker",action="store_true");a=p.parse_args()
    if a.worker:print(json.dumps(worker(json.load(sys.stdin)),allow_nan=False))
    elif a.directory and a.tl074:print(json.dumps(measure(a.directory,a.tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
    else:p.error("Require exact source and model")
